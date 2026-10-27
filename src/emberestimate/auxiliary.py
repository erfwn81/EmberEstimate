"""NASA raster context at its own resolution; never an individual-building damage label."""

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform as project_xy
from rasterio.warp import transform_geom
from shapely.geometry import mapping


def nasa_features(path, point):
    with rasterio.open(path) as source:
        x, y = project_xy("EPSG:32611", source.crs, [point.x], [point.y])
        row, col = source.index(x[0], y[0])
        data = source.read(1)
        valid = (source.dataset_mask() > 0) & np.isin(data, [0, 1])
        geometry = transform_geom("EPSG:32611", source.crs, mapping(point.buffer(60)))
        context = geometry_mask([geometry], out_shape=source.shape, transform=source.transform,
                                invert=True, all_touched=True) & valid
        in_bounds = 0 <= row < source.height and 0 <= col < source.width
        center_valid = bool(in_bounds and valid[row, col])
        return {"nasa_valid_pixel": center_valid,
                "nasa_radar_change": int(data[row, col]) if center_valid else None,
                "nasa_radar_change_fraction_60m": float(np.mean(data[context]))
                if np.any(context) else None,
                "nasa_context_valid_pixels": int(np.sum(context)),
                "nominal_resolution_m": 40, "field_validated": False}
