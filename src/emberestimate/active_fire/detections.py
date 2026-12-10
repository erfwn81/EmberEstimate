"""Fire detections with observation and availability times, in EPSG:32611.

GOES-16/17/18 FDC pixels (~2 x 3 km at Los Angeles from GOES-West) are kept as footprint
polygons; VIIRS I-band pixels (375 m at nadir) as points with an approximate radius.
``available`` is the file creation time in the NOAA archive, i.e. the earliest time a
forecaster could have read it.
"""

import re
from pathlib import Path

import numpy as np

from .sources import file_times

# FDC mask codes: 10-14 good/saturated/cloud-contaminated/high/medium-probability fire,
# 30-34 the temporally filtered versions. Low-probability codes 15 and 35 are excluded.
GOES_FIRE_CODES = (10, 11, 12, 13, 14, 30, 31, 32, 33, 34)
VIIRS_FIRE_CLASSES = (7, 8, 9)  # low, nominal, high confidence
VIIRS_SAMPLE_STEP = 64


def _to_utm(crs, xs, ys):
    from rasterio.warp import transform

    return transform(crs, "EPSG:32611", list(map(float, xs)), list(map(float, ys)))


def goes_detections(path: Path, box_utm) -> list[dict]:
    """Fire pixels of one GOES FDCC file whose centres fall inside ``box_utm``."""
    import rasterio
    from rasterio.warp import transform

    times = file_times(path.name, calendar=False)
    observed = times["start"] + (times["end"] - times["start"]) / 2
    satellite = re.search(r"_G(\d\d)_", path.name)
    source = f"goes{satellite.group(1)}" if satellite else "goes18"
    with rasterio.open(f"netcdf:{path}:Mask") as mask_source:
        crs, affine = mask_source.crs, mask_source.transform
        x0, y0, x1, y1 = box_utm
        gx, gy = transform("EPSG:32611", crs, [x0, x1, x0, x1], [y0, y0, y1, y1])
        pixels = [~affine * (x, y) for x, y in zip(gx, gy, strict=True)]
        cols = [int(np.floor(c)) for c, _ in pixels]
        rows = [int(np.floor(r)) for _, r in pixels]
        c0, c1 = max(min(cols) - 1, 0), max(cols) + 2
        r0, r1 = max(min(rows) - 1, 0), max(rows) + 2
        window = ((r0, r1), (c0, c1))
        mask = mask_source.read(1, window=window)
    with rasterio.open(f"netcdf:{path}:Power") as power_source:
        power = power_source.read(1, window=window).astype(float)
    detections = []
    for r, c in zip(*np.nonzero(np.isin(mask, GOES_FIRE_CODES)), strict=True):
        row, col = r + r0, c + c0
        corners = [affine * (col + dc, row + dr) for dc, dr in ((0, 0), (1, 0), (1, 1), (0, 1))]
        cx, cy = _to_utm(crs, [p[0] for p in corners], [p[1] for p in corners])
        centre_x, centre_y = float(np.mean(cx)), float(np.mean(cy))
        if not (x0 <= centre_x <= x1 and y0 <= centre_y <= y1):
            continue
        detections.append({
            "source": source, "observed": observed, "available": times["created"],
            "x": centre_x, "y": centre_y,
            "footprint": [(float(a), float(b)) for a, b in zip(cx, cy, strict=True)],
            "radius_m": float(np.sqrt(abs(_area(cx, cy)) / np.pi)),
            "frp_mw": None if not np.isfinite(power[r, c]) or power[r, c] < 0
            else float(power[r, c]),
            "code": int(mask[r, c])})
    return detections


def _area(xs, ys) -> float:
    return 0.5 * float(np.dot(xs, np.roll(ys, 1)) - np.dot(ys, np.roll(xs, 1)))


def sample_offset(full_mask: np.ndarray, sampled_mask: np.ndarray) -> tuple[int, int]:
    """Row/column offset of the 64-pixel sampled grid, found by matching the masks."""
    best, offset = -1.0, (0, 0)
    rows, cols = sampled_mask.shape
    for r0 in range(VIIRS_SAMPLE_STEP):
        for c0 in range(VIIRS_SAMPLE_STEP):
            sub = full_mask[r0::VIIRS_SAMPLE_STEP, c0::VIIRS_SAMPLE_STEP][:rows, :cols]
            if sub.shape != sampled_mask.shape:
                continue
            score = float((sub == sampled_mask).mean())
            if score > best:
                best, offset = score, (r0, c0)
    return offset


def interpolate_geolocation(sampled, offset, rows, cols):
    """Bilinear interpolation (linear extrapolation at edges) of a sampled lat/lon grid."""
    sample_rows = offset[0] + VIIRS_SAMPLE_STEP * np.arange(sampled.shape[0])
    sample_cols = offset[1] + VIIRS_SAMPLE_STEP * np.arange(sampled.shape[1])
    values = []
    for row, col in zip(rows, cols, strict=True):
        i = int(np.clip(np.searchsorted(sample_rows, row) - 1, 0, len(sample_rows) - 2))
        j = int(np.clip(np.searchsorted(sample_cols, col) - 1, 0, len(sample_cols) - 2))
        tr = (row - sample_rows[i]) / VIIRS_SAMPLE_STEP
        tc = (col - sample_cols[j]) / VIIRS_SAMPLE_STEP
        top = sampled[i, j] * (1 - tc) + sampled[i, j + 1] * tc
        bottom = sampled[i + 1, j] * (1 - tc) + sampled[i + 1, j + 1] * tc
        values.append(float(top * (1 - tr) + bottom * tr))
    return np.array(values)


def viirs_detections(path: Path, box_utm) -> list[dict]:
    import rasterio
    from rasterio.warp import transform

    times = file_times(path.name, calendar=True)
    satellite = path.name.split("_")[2]
    observed = times["start"] + (times["end"] - times["start"]) / 2

    def read(name):
        with rasterio.open(f'netcdf:"{path}":{name}') as source:
            return source.read(1)

    fire_mask = read("fire_mask")
    rows, cols = np.nonzero(np.isin(fire_mask, VIIRS_FIRE_CLASSES))
    if len(rows) == 0:
        return []
    offset = sample_offset(fire_mask, read("Sampled_FireMask"))
    lat = interpolate_geolocation(read("Sampled_Latitude").astype(float), offset, rows, cols)
    lon = interpolate_geolocation(read("Sampled_Longitude").astype(float), offset, rows, cols)
    xs, ys = transform("EPSG:4326", "EPSG:32611", list(lon), list(lat))
    # I-band pixels grow from 375 m at nadir to ~800 m at the swath edge.
    scan_fraction = np.abs(cols - fire_mask.shape[1] / 2) / (fire_mask.shape[1] / 2)
    x0, y0, x1, y1 = box_utm
    detections = []
    for k, (x, y) in enumerate(zip(xs, ys, strict=True)):
        if x0 <= x <= x1 and y0 <= y <= y1:
            detections.append({
                "source": f"viirs_{satellite}", "observed": observed,
                "available": times["created"], "x": float(x), "y": float(y),
                "footprint": None, "radius_m": float(190 + 210 * scan_fraction[k]),
                "frp_mw": None, "code": int(fire_mask[rows[k], cols[k]])})
    return detections
