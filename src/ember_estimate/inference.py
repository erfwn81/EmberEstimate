"""Building-level damage inference from pre/post rasters and footprints (research use only).

Reproduces the Phase 3 crop pipeline on arbitrary inputs: 937.5 m tiles on a 0.305 m grid,
a label-free stable mask, block coarse alignment applied to pre, block histogram matching,
224 px crops with a footprint-mask channel, then a frozen model with its validation-fitted
temperature. Output is GeoJSON (EPSG:4326) with probabilities, class, calibrated confidence
and review flags. Input attributes other than an identifier, structure type and footprint
source are dropped, so addresses or owner fields cannot be copied to the output.
"""

import json
import math
import time
from pathlib import Path

import numpy as np

POSTING = 0.30517578125
TILE = 3072 * POSTING
MARGIN = 256 * POSTING
CROP = 224
KEEP_PROPERTIES = ("id", "structure_type", "footprint_source", "assoc_status")
LOW_CONFIDENCE = 0.8
LARGE_SHIFT_M = 15.0


def load_footprints(path, crs="EPSG:32611"):
    """GeoJSON polygons → [(id, shapely polygon in ``crs``, kept properties)]."""
    from rasterio.warp import transform_geom
    from shapely.geometry import shape

    collection = json.loads(Path(path).read_text())
    source_crs = (collection.get("crs", {}).get("properties", {}).get("name") or "EPSG:4326")
    source_crs = source_crs.replace("urn:ogc:def:crs:EPSG::", "EPSG:")
    if source_crs.upper() in ("OGC:CRS84", "URN:OGC:DEF:CRS:OGC:1.3:CRS84"):
        source_crs = "EPSG:4326"
    footprints = []
    for index, feature in enumerate(collection["features"]):
        geometry = feature["geometry"]
        if source_crs != crs:
            geometry = transform_geom(source_crs, crs, geometry)
        polygon = shape(geometry)
        if polygon.is_empty or not polygon.is_valid or polygon.area <= 0:
            continue
        properties = feature.get("properties") or {}
        identifier = feature.get("id", properties.get("id", index))
        kept = {k: properties[k] for k in KEEP_PROPERTIES if k in properties and k != "id"}
        footprints.append((identifier, polygon, kept))
    return footprints


def footprints_from_bbox(bbox, crs="EPSG:32611"):
    """Query ORNL/FEMA USA Structures for a lon/lat bbox (allow-listed fields only)."""
    from rasterio.warp import transform_bounds
    from shapely.geometry import Polygon

    from emberestimate.arcgis import page_features

    layer = ("https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
             "USA_Structures_View/FeatureServer/0")
    left, bottom, right, top = transform_bounds("EPSG:4326", crs, *bbox)
    envelope = {"xmin": left, "ymin": bottom, "xmax": right, "ymax": top,
                "spatialReference": {"wkid": int(crs.split(":")[1])}}
    result = page_features(layer, {"geometryType": "esriGeometryEnvelope",
                                   "geometry": json.dumps(envelope), "inSR": crs.split(":")[1],
                                   "spatialRel": "esriSpatialRelIntersects",
                                   "outSR": crs.split(":")[1]}, ["OBJECTID"], 2000)
    return [(f"usa-{row['attributes']['OBJECTID']}", Polygon(row["geometry"]["rings"][0]),
             {"footprint_source": "ornl_fema_usa_structures"}) for row in result["features"]]


class Backend:
    """Frozen release directory → calibrated class probabilities (torch or ONNX)."""

    def __init__(self, release, backend="torch", device=None):
        self.release = Path(release)
        info = json.loads((self.release / "release.json").read_text())
        self.config, self.temperature = info["config"], float(info["temperature"])
        self.task = self.config["task"]
        self.backend = backend
        if backend == "onnx":
            import onnxruntime

            providers = (["CUDAExecutionProvider", "CPUExecutionProvider"]
                         if device == "cuda" else ["CPUExecutionProvider"])
            self.session = onnxruntime.InferenceSession(str(self.release / "model.onnx"),
                                                        providers=providers)
            self.calibrated = True  # the exported graph already divides by T
        else:
            import torch

            from ember_estimate.training.checkpointing import load_checkpoint
            from ember_estimate.training.phase3 import build_model

            self.device = torch.device(device or ("cuda" if torch.cuda.is_available()
                                                  else "cpu"))
            settings = self.config | {"model": self.config["model"] | {"pretrained": False}}
            self.model = build_model(settings, self.device).eval()
            self.model.load_state_dict(load_checkpoint(self.release / "model.pt")["model"])
            self.calibrated = False

    def __call__(self, pre, post, mask):
        """Float32 (N,3,H,W), (N,3,H,W), (N,1,H,W) normalized arrays → (N, C) probabilities."""
        if self.backend == "onnx":
            # Exporters drop unused graph inputs (e.g. mask for a no-mask model).
            arrays = {"pre": pre, "post": post, "mask": mask}
            logits = self.session.run(None, {i.name: arrays[i.name]
                                             for i in self.session.get_inputs()})[0]
        else:
            import torch

            with torch.no_grad(), torch.autocast(self.device.type, enabled=False):
                batch = {k: torch.from_numpy(v).to(self.device)
                         for k, v in (("pre", pre), ("post", post), ("mask", mask))}
                logits = self.model(batch).float().cpu().numpy()
        logits = logits if self.calibrated else logits / self.temperature
        z = np.exp(logits - logits.max(1, keepdims=True))
        return z / z.sum(1, keepdims=True)


def read_tile(path, bounds):
    import rasterio

    from emberestimate.raster import read_grid

    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(path) as source:
            data, valid, transform = read_grid(source, bounds, POSTING)
    return data, valid, transform


def normalize(image):
    from ember_estimate.data.phase3 import MEAN, STD

    return ((image.astype(np.float32) / 255) - MEAN) / STD


def predict(footprints, pre_path, post_path, backend, batch_size=64, log=print):
    """Run the crop pipeline tile by tile; returns per-footprint results and timings."""
    from shapely.geometry import box

    from emberestimate.phase3 import (
        MIN_FOOTPRINT_M2,
        REVIEW_STRUCTURE_TYPES,
        apply_lut,
        coarse_shift,
        crop_nodata,
        histogram_lut,
    )
    from emberestimate.raster import building_mask, cut, registered_crop
    from emberestimate.registration import reference_mask

    started = time.perf_counter()
    centroids = [polygon.centroid for _, polygon, _ in footprints]
    # Each building belongs to exactly one tile (floor division, as for the dataset blocks).
    assignment = {}
    for i, c in enumerate(centroids):
        assignment.setdefault((math.floor(c.x / TILE), math.floor(c.y / TILE)), []).append(i)
    tiles = sorted(assignment)
    full = {"width_fraction": 0, "corridors": [], "polygons": [[[0, 0], [1, 0], [1, 1], [0, 1]]]}
    results, model_seconds = [], 0.0
    for tile_index, (column, row) in enumerate(tiles, 1):
        members = assignment[(column, row)]
        bounds = (column * TILE - MARGIN, row * TILE - MARGIN,
                  (column + 1) * TILE + MARGIN, (row + 1) * TILE + MARGIN)
        post, post_valid, transform = read_tile(post_path, bounds)
        pre, pre_valid, _ = read_tile(pre_path, bounds)
        polygons = [p for _, p, _ in footprints if p.intersects(box(*bounds))]
        stable = reference_mask(post_valid.shape, transform, polygons, full,
                                pre_valid & post_valid)
        coarse = coarse_shift(np.moveaxis(pre, 0, -1), np.moveaxis(post, 0, -1), stable,
                              POSTING)
        lut = None
        if stable.sum() >= 1000:
            sample = np.flatnonzero(stable.ravel())[::7]
            lut = histogram_lut(pre.reshape(3, -1)[:, sample].T, post.reshape(3, -1)[:, sample].T)
        shift = ((coarse["shift_x_px"], coarse["shift_y_px"]) if coarse["confident"]
                 else (0.0, 0.0))
        move = {"correction_applied": shift != (0.0, 0.0), "shift_x_px": -shift[0],
                "shift_y_px": -shift[1]}
        crops = []
        for i in members:
            identifier, polygon, properties = footprints[i]
            c = centroids[i]
            col, row_px = ~transform * (c.x, c.y)
            col, row_px = int(np.floor(col)), int(np.floor(row_px))
            left = transform.c + (col - CROP // 2) * POSTING
            top = transform.f - (row_px - CROP // 2) * POSTING
            crop_bounds = (left, top - CROP * POSTING, left + CROP * POSTING, top)
            post_crop, post_crop_valid, crop_transform = cut(post, post_valid, transform,
                                                             crop_bounds, POSTING)
            pre_crop, pre_crop_valid, _ = registered_crop(pre, pre_valid, transform,
                                                          crop_bounds, POSTING, move)
            if lut is not None:
                pre_crop = apply_lut(pre_crop, lut)
            mask = building_mask(polygon, crop_transform, post_crop_valid.shape)
            try:
                nodata = max(crop_nodata(pre_crop_valid), crop_nodata(post_crop_valid))
            except AssertionError:
                nodata = 1.0
            flags = []
            if nodata > 0.2:
                flags.append("nodata_over_20_percent")
            if not coarse["confident"]:
                flags.append("coarse_unmeasurable_georeference_fallback")
            elif coarse["coarse_shift_m"] > LARGE_SHIFT_M:
                flags.append("large_shift")
            if (properties.get("structure_type") in REVIEW_STRUCTURE_TYPES
                    or polygon.area < MIN_FOOTPRINT_M2):
                flags.append("accessory_or_small_structure")
            source = properties.get("footprint_source", "")
            if source.startswith("microsoft") or source == "fixed_15m_square" or \
                    properties.get("assoc_status") in ("missing_footprint", "ms_fallback"):
                flags.append("missing_or_fallback_footprint")
            crops.append((i, normalize(pre_crop), normalize(post_crop),
                          mask[None].astype(np.float32), flags, nodata))
        for start in range(0, len(crops), batch_size):
            chunk = crops[start:start + batch_size]
            model_started = time.perf_counter()
            probabilities = backend(np.stack([c[1] for c in chunk]),
                                    np.stack([c[2] for c in chunk]),
                                    np.stack([c[3] for c in chunk]))
            model_seconds += time.perf_counter() - model_started
            for (i, _, _, _, flags, nodata), p in zip(chunk, probabilities, strict=True):
                confidence = float(p.max())
                if confidence < LOW_CONFIDENCE:
                    flags = flags + ["low_confidence"]
                results.append((i, p, confidence, flags, nodata, coarse))
        log(f"tile {tile_index}/{len(tiles)}: {len(members)} buildings")
    return results, {"total_seconds": time.perf_counter() - started,
                     "model_seconds": model_seconds, "buildings": len(results)}


def to_geojson(footprints, results, backend, crs="EPSG:32611"):
    from rasterio.warp import transform_geom
    from shapely.geometry import mapping

    classes = (["not_destroyed", "destroyed"] if backend.task == "binary"
               else ["no_damage", "damaged", "destroyed"])
    features = []
    for i, p, confidence, flags, nodata, coarse in sorted(results, key=lambda r: r[0]):
        identifier, polygon, properties = footprints[i]
        features.append({
            "type": "Feature", "id": identifier,
            "geometry": transform_geom(crs, "EPSG:4326", mapping(polygon)),
            "properties": {
                "id": identifier, **{k: v for k, v in properties.items()},
                "predicted_class": classes[int(p.argmax())],
                "p_destroyed": float(p[-1]),
                "class_probabilities": dict(zip(classes, map(float, p), strict=True)),
                "calibrated_confidence": confidence, "flags": flags,
                "crop_nodata_fraction": nodata,
                "coarse_shift_m": coarse.get("coarse_shift_m") if coarse["confident"] else None,
            }})
    return {"type": "FeatureCollection", "features": features,
            "properties": {"model": str(backend.release), "task": backend.task,
                           "temperature": backend.temperature,
                           "notice": "Research estimate of visible damage from imagery. Not an "
                                     "insurance, engineering, appraisal or official assessment."}}


def run(args):
    footprints = (load_footprints(args.footprints) if args.footprints
                  else footprints_from_bbox(args.bbox))
    if not footprints:
        raise ValueError("No valid footprints")
    backend = Backend(args.model, args.backend, args.device)
    results, timing = predict(footprints, args.pre, args.post, backend, args.batch_size,
                              log=lambda message: print(message, flush=True))
    collection = to_geojson(footprints, results, backend)
    collection["properties"]["timing"] = timing | {
        "buildings_per_second": timing["buildings"] / timing["total_seconds"]}
    Path(args.output).write_text(json.dumps(collection) + "\n")
    return {"buildings": timing["buildings"], "output": str(args.output),
            "buildings_per_second": round(collection["properties"]["timing"]
                                          ["buildings_per_second"], 2)}
