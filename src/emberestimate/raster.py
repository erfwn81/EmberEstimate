"""Explicit common-grid crops, masks and nodata checks. GSD is never inferred from CRS."""

import math
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds
from shapely.geometry import mapping


def grid(bounds, resolution: float):
    if resolution <= 0 or not math.isfinite(resolution):
        raise ValueError("Positive finite resolution required")
    left, bottom, right, top = bounds
    if not all(math.isfinite(x) for x in bounds) or right <= left or top <= bottom:
        raise ValueError("Invalid grid bounds")
    left = math.floor(left / resolution) * resolution
    top = math.ceil(top / resolution) * resolution
    width = math.ceil((right - left) / resolution)
    height = math.ceil((top - bottom) / resolution)
    if width * height > 16_000_000:
        raise ValueError("Pilot grid exceeds 16 million pixels")
    return from_origin(left, top, resolution, resolution), width, height


def read_grid(source, bounds, resolution: float, crs="EPSG:32611"):
    transform, width, height = grid(bounds, resolution)
    data = np.zeros((3, height, width), dtype=np.uint8)
    valid = np.zeros((height, width), dtype=np.uint8)
    # Read a bounded window BEFORE warping, so GDAL's warper never performs hidden remote I/O.
    # At most twice the destination dimensions retains extra sampling detail for reprojection.
    native_bounds = transform_bounds(crs, source.crs, *bounds, densify_pts=21)
    window = from_bounds(*native_bounds, transform=source.transform).round_offsets().round_lengths()
    window = window.intersection(rasterio.windows.Window(0, 0, source.width, source.height))
    sample_height = min(int(window.height), height * 2)
    sample_width = min(int(window.width), width * 2)
    sample = source.read([1, 2, 3], window=window,
                         out_shape=(3, sample_height, sample_width),
                         resampling=Resampling.bilinear)
    sample_transform = source.window_transform(window) * Affine.scale(
        window.width / sample_width, window.height / sample_height)
    for band in range(3):
        reproject(source=sample[band], destination=data[band],
                  src_transform=sample_transform, src_crs=source.crs,
                  dst_transform=transform, dst_crs=crs, resampling=Resampling.bilinear)
    source_mask = source.dataset_mask(window=window, out_shape=(sample_height, sample_width))
    reproject(source=source_mask, destination=valid,
              src_transform=sample_transform, src_crs=source.crs,
              dst_transform=transform, dst_crs=crs, resampling=Resampling.nearest)
    return data, valid > 0, transform


def write_rgb(path: Path, data, valid, transform, crs="EPSG:32611"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", width=data.shape[2], height=data.shape[1],
                       count=3, dtype="uint8", crs=crs, transform=transform,
                       compress="deflate") as dst:
        dst.write(data)
        dst.write_mask(valid.astype(np.uint8) * 255)


def quality(data, valid) -> dict:
    if data.ndim != 3 or data.shape[0] != 3 or valid.shape != data.shape[1:]:
        raise ValueError("Incompatible image and validity mask")
    if not data.size or not valid.size:
        return {"valid_fraction": 0.0, "all_nodata": True, "empty_crop": True}
    return {"valid_fraction": float(np.mean(valid)), "all_nodata": not bool(np.any(valid)),
            "empty_crop": bool(np.any(valid) and np.max(np.ptp(data[:, valid], axis=1)) == 0)}


def building_mask(polygon, transform, shape):
    if polygon.is_empty or not polygon.is_valid:
        raise ValueError("Valid footprint required")
    return rasterize([(mapping(polygon), 1)], out_shape=shape, transform=transform,
                     fill=0, all_touched=False, dtype="uint8")


def cut(data, valid, full_transform, bounds, resolution):
    transform, width, height = grid(bounds, resolution)
    col = round((transform.c - full_transform.c) / resolution)
    row = round((full_transform.f - transform.f) / resolution)
    result = np.zeros((3, height, width), np.uint8)
    output_valid = np.zeros((height, width), bool)
    left, top = max(0, col), max(0, row)
    right, bottom = min(data.shape[2], col + width), min(data.shape[1], row + height)
    if right > left and bottom > top:
        target = (slice(top - row, bottom - row), slice(left - col, right - col))
        result[:, target[0], target[1]] = data[:, top:bottom, left:right]
        output_valid[target] = valid[top:bottom, left:right]
    return result, output_valid, transform


def registered_crop(data, valid, transform, bounds, resolution, registration):
    from emberestimate.registration import correct_translation

    padding = (max(abs(registration.get("shift_x_px", 0)),
                   abs(registration.get("shift_y_px", 0))) + 3) * resolution
    padded_bounds = (bounds[0] - padding, bounds[1] - padding,
                     bounds[2] + padding, bounds[3] + padding)
    padded, padded_valid, padded_transform = cut(data, valid, transform, padded_bounds, resolution)
    corrected, padded_valid = correct_translation(np.moveaxis(padded, 0, -1), padded_valid,
                                                  registration)
    return cut(np.moveaxis(corrected, -1, 0), padded_valid, padded_transform, bounds, resolution)
