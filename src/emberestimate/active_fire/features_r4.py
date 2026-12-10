"""Protocol revision 4 features (registered 2026-12-09 before any of them was computed).

F1 vegetation  - USDA NAIP 2024 (pre-fire), four bands at 2.5 m: NDVI and vegetated share in a
                 0-30 m disc and a 30-100 m ring around each building point.
F2 neighbours  - from the reached flags of the regional building set at the issue time (which
                 depend only on detections available then): how much of the neighbourhood is
                 already inside the known fire area, and how recently.
F3 geometry    - detections available at the issue time and the HRRR wind at the building:
                 fire size, detections upwind of the building, and the offset from the nearest
                 detection along and across the wind.

No feature reads an outcome, a perimeter or anything published after the issue time.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

from .dataset import FAR_M, RECENT, Winds, known_fire

NAIP = "https://apps.geo.fpac.usda.gov/geo-imagery/rest/services/naip/conus_naip/ImageServer"
NAIP_RULE = {"mosaicMethod": "esriMosaicNorthwest", "where": "Name LIKE '%_2024%'"}
NAIP_RES_M = 2.5
NAIP_TILE_M = 1000.0
VEG_NDVI = 0.3

VEGETATION_FEATURES = ["ndvi_r0_30", "ndvi_r30_100", "veg_r0_30", "veg_r30_100"]
NEIGHBOUR_FEATURES = ["reached_r100", "reached_share_r300", "log_d_reached", "newly_reached_r500"]
GEOMETRY_FEATURES = ["log_fire_points", "upwind_points_3km", "along_wind_m", "cross_wind_m"]
R4_FEATURES = VEGETATION_FEATURES + NEIGHBOUR_FEATURES + GEOMETRY_FEATURES


# --------------------------------------------------------------------------- F1 vegetation
def naip_tiles(bounds: tuple[float, float, float, float]) -> list[tuple[float, float]]:
    x0, y0, x1, y1 = bounds
    xs = np.arange(np.floor(x0 / NAIP_TILE_M) * NAIP_TILE_M, x1, NAIP_TILE_M)
    ys = np.arange(np.floor(y0 / NAIP_TILE_M) * NAIP_TILE_M, y1, NAIP_TILE_M)
    return [(float(x), float(y)) for x in xs for y in ys]


def fetch_naip_tile(x: float, y: float, directory: Path, rule: dict | None = None) -> Path:
    """One 1 km x 1 km four-band NAIP 2024 tile at 2.5 m in UTM 11N (idempotent)."""
    path = directory / f"naip2024_{int(x)}_{int(y)}.tif"
    if path.exists() and path.stat().st_size > 0:
        return path
    size = int(NAIP_TILE_M / NAIP_RES_M)
    params = {"bbox": f"{x},{y},{x + NAIP_TILE_M},{y + NAIP_TILE_M}", "bboxSR": "32611",
              "imageSR": "32611", "size": f"{size},{size}", "format": "tiff",
              "pixelType": "U8", "interpolation": "RSP_BilinearInterpolation", "f": "image",
              "mosaicRule": json.dumps(rule or NAIP_RULE)}
    url = f"{NAIP}/exportImage?{urlencode(params, quote_via=quote)}"
    last = None
    for _attempt in range(4):
        try:
            with urlopen(Request(url, headers={"User-Agent": "EmberEstimate/0.3 research"}),
                         timeout=120) as response:
                payload = response.read()
            if payload[:2] in (b"II", b"MM"):
                directory.mkdir(parents=True, exist_ok=True)
                partial = path.with_suffix(".partial")
                partial.write_bytes(payload)
                partial.rename(path)
                return path
            last = ValueError(f"not a TIFF: {payload[:120]!r}")
        except OSError as error:  # network hiccup: retry
            last = error
    raise RuntimeError(f"NAIP tile {x},{y} failed: {last}")


def naip_catalog(bounds: tuple[float, float, float, float]) -> list[dict]:
    """Primary NAIP catalogue items (name, flight date) under the bounds (UTM 11N) that the
    mosaic rule can draw from. Used to check that no source tile postdates an ignition."""
    params = {"where": f"({NAIP_RULE['where']}) AND Category = 1",
              "geometry": ",".join(str(v) for v in bounds),
              "geometryType": "esriGeometryEnvelope", "inSR": "32611",
              "spatialRel": "esriSpatialRelIntersects", "outFields": "OBJECTID,Name,QQDATE",
              "returnGeometry": "false", "f": "json"}
    url = f"{NAIP}/query?{urlencode(params, quote_via=quote)}"
    with urlopen(Request(url, headers={"User-Agent": "EmberEstimate/0.3 research"}),
                 timeout=120) as response:
        payload = json.loads(response.read())
    if "features" not in payload:
        raise RuntimeError(f"NAIP catalogue query failed: {payload}")
    items = []
    for feature in payload["features"]:
        name = feature["attributes"]["Name"]
        stamp = name.rsplit("_", 1)[-1]
        flown = pd.Timestamp(f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}", tz="UTC") \
            if stamp.isdigit() and len(stamp) == 8 else \
            pd.Timestamp(feature["attributes"]["QQDATE"], unit="ms", tz="UTC")
        items.append({"objectid": feature["attributes"].get("OBJECTID"), "name": name,
                      "flown": flown})
    return items


def rule_excluding(objectids: list[int]) -> dict:
    """The NAIP mosaic rule without the given catalogue items (revision 5 amendment 2)."""
    if not objectids:
        return dict(NAIP_RULE)
    ids = ",".join(str(int(i)) for i in sorted(objectids))
    return NAIP_RULE | {"where": f"({NAIP_RULE['where']}) AND OBJECTID NOT IN ({ids})"}


def fetch_naip(bounds, directory: Path, threads: int = 4, tiles=None,
               rule: dict | None = None) -> list[Path]:
    """All tiles in ``bounds``, or only the given tile origins."""
    tiles = naip_tiles(bounds) if tiles is None else tiles
    with ThreadPoolExecutor(threads) as pool:
        return list(pool.map(lambda t: fetch_naip_tile(*t, directory, rule), tiles))


def _disc(radius_px: float, inner_px: float = 0.0) -> np.ndarray:
    r = int(np.ceil(radius_px))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    rr = np.hypot(xx, yy)
    kernel = ((rr <= radius_px) & (rr >= inner_px)).astype(np.float32)
    return kernel / kernel.sum()


def vegetation_features(xy: np.ndarray, tiles: list[Path]) -> pd.DataFrame:
    """NDVI disc/ring means and vegetated shares at building points from NAIP tiles."""
    import rasterio
    from rasterio.merge import merge
    from scipy.signal import fftconvolve

    sources = [rasterio.open(p) for p in tiles]
    try:
        mosaic, transform = merge(sources, nodata=0)
    finally:
        for s in sources:
            s.close()
    red, nir = mosaic[0].astype(np.float32), mosaic[3].astype(np.float32)
    valid = (mosaic[:3].sum(axis=0) > 0).astype(np.float32)
    ndvi = np.where(valid > 0, (nir - red) / np.maximum(nir + red, 1.0), 0.0).astype(np.float32)
    veg = ((ndvi > VEG_NDVI) & (valid > 0)).astype(np.float32)
    rows, cols = rasterio.transform.rowcol(transform, xy[:, 0], xy[:, 1])
    rows = np.clip(np.asarray(rows), 0, ndvi.shape[0] - 1)
    cols = np.clip(np.asarray(cols), 0, ndvi.shape[1] - 1)
    out = {}
    for name, (outer, inner) in {"r0_30": (30.0, 0.0), "r30_100": (100.0, 30.0)}.items():
        kernel = _disc(outer / NAIP_RES_M, inner / NAIP_RES_M)
        weight = fftconvolve(valid, kernel, mode="same")
        weight = np.where(weight > 1e-3, weight, np.nan)
        out[f"ndvi_{name}"] = (fftconvolve(ndvi * valid, kernel, mode="same") / weight)[rows, cols]
        out[f"veg_{name}"] = (fftconvolve(veg, kernel, mode="same") / weight)[rows, cols]
    return pd.DataFrame(out)


def needed_tiles(xy: np.ndarray, pad: float) -> list[tuple[float, float]]:
    """Origins of the NAIP tiles that intersect a +-pad box around any point (pad < tile)."""
    keys = set()
    for dx in (-pad, pad):
        for dy in (-pad, pad):
            ox = np.floor((xy[:, 0] + dx) / NAIP_TILE_M) * NAIP_TILE_M
            oy = np.floor((xy[:, 1] + dy) / NAIP_TILE_M) * NAIP_TILE_M
            keys |= set(zip(ox.tolist(), oy.tolist(), strict=True))
    return sorted(keys)


def vegetation_features_tiled(xy: np.ndarray, tiles: dict[tuple[float, float], Path]
                              ) -> pd.DataFrame:
    """Same values as :func:`vegetation_features` over the full mosaic, computed one tile at a
    time from that tile's 3 x 3 neighbourhood (the 100 m kernels never reach further), so a
    large rural area does not need one mosaic of the whole bounding box. Tiles absent from
    ``tiles`` count as no data, exactly as the zero fill of the full mosaic."""
    origin = np.floor(xy / NAIP_TILE_M) * NAIP_TILE_M
    out = pd.DataFrame(np.nan, index=range(len(xy)), columns=VEGETATION_FEATURES)
    groups = pd.DataFrame({"x": origin[:, 0], "y": origin[:, 1]}).groupby(["x", "y"]).indices
    for (ox, oy), index in groups.items():
        neighbourhood = [tiles[(ox + dx * NAIP_TILE_M, oy + dy * NAIP_TILE_M)]
                         for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                         if (ox + dx * NAIP_TILE_M, oy + dy * NAIP_TILE_M) in tiles]
        if (ox, oy) not in tiles:
            raise ValueError(f"NAIP tile {ox},{oy} under a building is missing")
        values = vegetation_features(xy[index], neighbourhood)
        out.loc[index, VEGETATION_FEATURES] = values[VEGETATION_FEATURES].to_numpy()
    return out


# --------------------------------------------------------------------------- F2 neighbours
def _adjacency(target_xy: np.ndarray, source_xy: np.ndarray, radius: float):
    """Sparse targets x sources matrix of pairs within ``radius`` (self-pairs at 0 m removed)."""
    from scipy.sparse import csr_matrix
    from scipy.spatial import cKDTree

    pairs = cKDTree(target_xy).sparse_distance_matrix(cKDTree(source_xy), radius,
                                                      output_type="ndarray")
    keep = pairs["v"] > 0.5  # a target is also in the regional set; drop its own point
    return csr_matrix((np.ones(keep.sum(), np.float32), (pairs["i"][keep], pairs["j"][keep])),
                      shape=(len(target_xy), len(source_xy)))


def neighbour_features(targets: pd.DataFrame, regional: pd.DataFrame,
                       regional_rows: pd.DataFrame) -> pd.DataFrame:
    """F2 per (target building, issue). ``regional_rows`` holds record_id, issue, reached."""
    from scipy.spatial import cKDTree

    txy = targets[["x", "y"]].to_numpy()
    rxy = regional[["x", "y"]].to_numpy()
    position = pd.Series(np.arange(len(regional)), index=regional["record_id"].to_numpy())
    a100, a300, a500 = (_adjacency(txy, rxy, r) for r in (100.0, 300.0, 500.0))
    n300 = np.asarray(a300.sum(axis=1)).ravel()
    issues = sorted(regional_rows["issue"].unique())
    masks = {}
    for issue, part in regional_rows.groupby("issue"):
        mask = np.zeros(len(regional), np.float32)
        hit = part.loc[part["reached"], "record_id"]
        mask[position[hit[hit.isin(position.index)]].to_numpy()] = 1.0
        masks[issue] = mask
    frames = []
    for k, issue in enumerate(issues):
        mask = masks[issue]
        before = masks[issues[k - 2]] if k >= 2 else np.zeros_like(mask)
        reached_xy = rxy[mask > 0]
        if len(reached_xy):
            distance, _ = cKDTree(reached_xy).query(txy)
        else:
            distance = np.full(len(txy), FAR_M)
        frames.append(pd.DataFrame({
            "record_id": targets["record_id"].to_numpy(), "issue": issue,
            "reached_r100": a100 @ mask,
            "reached_share_r300": np.where(n300 > 0, (a300 @ mask) / np.maximum(n300, 1), 0.0),
            "log_d_reached": np.log1p(np.minimum(distance, FAR_M)),
            "newly_reached_r500": a500 @ np.clip(mask - before, 0, 1)}))
    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------------------------------- F3 geometry
def fire_points(known: pd.DataFrame) -> np.ndarray:
    """VIIRS detection points plus the centres of distinct GOES pixel footprints."""
    points = [known.loc[known["source"] != "goes18", ["x", "y"]].to_numpy()]
    goes = known[known["source"] == "goes18"]
    if len(goes):
        unique = {tuple(map(tuple, f)) for f in goes["footprint"]}
        points.append(np.array([np.asarray(f, float)[:-1].mean(axis=0) for f in unique]))
    stacked = np.vstack([p for p in points if len(p)]) if any(len(p) for p in points) else \
        np.empty((0, 2))
    return stacked


def geometry_features(targets: pd.DataFrame, detections: pd.DataFrame, winds: Winds,
                      issues) -> pd.DataFrame:
    from scipy.spatial import cKDTree

    txy = targets[["x", "y"]].to_numpy()
    tree_t = cKDTree(txy)
    frames = []
    for issue in issues:
        known = known_fire(detections, issue)
        points = fire_points(known)
        out = pd.DataFrame({"record_id": targets["record_id"].to_numpy(), "issue": issue})
        out["log_fire_points"] = np.log1p(len(points))
        if not len(points):
            out["upwind_points_3km"] = 0.0
            out["along_wind_m"] = -FAR_M
            out["cross_wind_m"] = FAR_M
            frames.append(out)
            continue
        u, v, _, _ = winds.sample(issue, txy[:, 0], txy[:, 1])
        speed = np.hypot(u, v)
        ux, uy = np.where(speed > 0, u / np.maximum(speed, 1e-6), 0), \
            np.where(speed > 0, v / np.maximum(speed, 1e-6), 0)
        # Upwind detections: the point lies within 45 degrees of the direction the wind comes from.
        pairs = tree_t.sparse_distance_matrix(cKDTree(points), 3000.0, output_type="ndarray")
        i, j, dist = pairs["i"], pairs["j"], pairs["v"]
        dx, dy = points[j, 0] - txy[i, 0], points[j, 1] - txy[i, 1]
        cos = -(dx * ux[i] + dy * uy[i]) / np.maximum(dist, 1e-6)
        upwind = (cos >= np.cos(np.radians(45))) & (speed[i] > 0)
        out["upwind_points_3km"] = np.bincount(i[upwind], minlength=len(txy)).astype(float)
        _, nearest = cKDTree(points).query(txy)
        ox, oy = txy[:, 0] - points[nearest, 0], txy[:, 1] - points[nearest, 1]
        offset = np.hypot(ox, oy)
        out["along_wind_m"] = np.where(speed > 0, ox * ux + oy * uy, 0.0)
        out["cross_wind_m"] = np.where(speed > 0, np.abs(ox * uy - oy * ux), offset)
        frames.append(out)
    return pd.concat(frames, ignore_index=True)


__all__ = ["R4_FEATURES", "VEGETATION_FEATURES", "NEIGHBOUR_FEATURES", "GEOMETRY_FEATURES",
           "fetch_naip", "naip_catalog", "needed_tiles", "rule_excluding",
           "vegetation_features",
           "vegetation_features_tiled", "neighbour_features",
           "geometry_features", "RECENT"]
