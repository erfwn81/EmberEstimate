"""Multi-fire building tables and forecast-time features (protocol revision 4).

One code path for every registry fire, Palisades and Eaton included:

* buildings: residential, accessible DINS records (``inspected``) plus uninspected residential
  USA Structures footprints of at least 60 m2 more than 15 m from any DINS point (labelled not
  destroyed), in the DINS extent + 600 m, i.e. the revision 3 regional population;
* structures: every footprint centroid plus every DINS point (any type) with no footprint
  within 20 m. Density features count these, so a destroyed home missing from a footprint
  layer drawn after the fire is still counted (older fires; see D038);
* the revision 3 features are computed exactly as before (dataset.static_features and
  dataset.dynamic_features), and revision 4 adds the forecast-time features in
  ``V4_DYNAMIC`` (all read only inputs available at the issue time).
"""

import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from . import DESTROYED, EXCLUDED_DAMAGE, RESIDENTIAL_PREFIXES, dataset
from .fires import MIN_CLASS, REGISTRY, fire_dir, inputs

MATCH_M = 20.0
FRP_RADIUS_M = 5000.0
SHARE_RADIUS_M = 300.0
DAMAGE_CODES = {"No Damage": 0, "Affected (1-9%)": 1, "Affected (>0-10%)": 1,
                "Minor (10-25%)": 2, "Major (26-50%)": 3, "Major (25-50%)": 3,
                DESTROYED: 4}  # 9 = not inspected

V4_STATIC = ["nn_building_dist_m", "bld_count_r30", "bld_count_r100", "bld_count_r300",
             "slope_deg", "slope_r100_deg", "tpi300_m", "dist_wildland_m",
             "fuel_wildland_r0_30", "fuel_wildland_r30_100", "fuel_wildland_r100_300"]
V4_DYNAMIC = ["log_d_known", "log_d_recent", "approach_m_per_h", "downwind_cos", "log_ember",
              "wind_speed_front", "gust_building", "hours_since_ignition", "has_viirs",
              "downwind_km", "crosswind_km", "wind_push", "log_fire_area_km2",
              "log_area_ratio_3h", "log_frp_near", "reached_share_r300", "path_slope"]


# --------------------------------------------------------------------------- buildings
def _footprints(path: Path):
    import shapely

    features = json.loads(path.read_text())["features"]
    polygons = [shapely.Polygon(f["geometry"]["rings"][0]) for f in features]
    return features, polygons


def load_dins(fire: str) -> pd.DataFrame:
    rows = []
    for feature in json.loads(inputs(fire)["dins"].read_text())["features"]:
        props = feature["properties"]
        x, y = feature["geometry"]["coordinates"][:2]
        rows.append({"record_id": int(props["OBJECTID"]), "x": float(x), "y": float(y),
                     "structure_type": str(props["STRUCTURETYPE"]),
                     "damage": str(props["DAMAGE"])})
    return pd.DataFrame(rows)


def build_buildings(fire: str) -> tuple[pd.DataFrame, np.ndarray, dict]:
    """Regional building table (with ``inspected``) and the structure point set."""
    import shapely

    dins = load_dins(fire)
    features, polygons = _footprints(inputs(fire)["footprints"])
    tree = shapely.STRtree(polygons)
    points = shapely.points(dins[["x", "y"]].to_numpy())
    (point_i, poly_i), distance = tree.query_nearest(points, max_distance=MATCH_M,
                                                    return_distance=True, all_matches=False)
    match = pd.DataFrame({"i": point_i, "j": poly_i, "d": distance}).sort_values("d")
    match = match.drop_duplicates("i")
    area = np.full(len(dins), np.nan)
    area[match["i"].to_numpy()] = shapely.area(np.asarray(polygons)[match["j"].to_numpy()])
    dins["footprint_area_m2"] = area
    dins["has_footprint"] = np.isfinite(area)

    centroids = shapely.get_coordinates(shapely.centroid(np.asarray(polygons)))
    unmatched = ~dins["has_footprint"].to_numpy()
    structures = np.vstack([centroids, dins.loc[unmatched, ["x", "y"]].to_numpy()])

    residential = dins["structure_type"].str.startswith(RESIDENTIAL_PREFIXES)
    keep = residential & ~dins["damage"].isin(EXCLUDED_DAMAGE)
    inspected = dins[keep].copy()
    inspected["destroyed"] = (inspected["damage"] == DESTROYED).astype(int)
    inspected["inspected"] = True

    from scipy.spatial import cKDTree

    dins_tree = cKDTree(dins[["x", "y"]].to_numpy())
    linked = set(match["j"].tolist())
    extra = []
    for j, (feature, polygon) in enumerate(zip(features, polygons, strict=True)):
        attributes = feature["attributes"]
        if attributes.get("OCC_CLS") != "Residential" or j in linked:
            continue
        if polygon.area < 60.0:
            continue
        cx, cy = centroids[j]
        if dins_tree.query([cx, cy])[0] <= 15.0:
            continue
        extra.append({"record_id": 10_000_000 + int(attributes["OBJECTID"]), "x": float(cx),
                      "y": float(cy), "structure_type": "USA Structures residential",
                      "damage": "Uninspected", "footprint_area_m2": float(polygon.area),
                      "has_footprint": True, "destroyed": 0, "inspected": False})
    frame = pd.concat([inspected, pd.DataFrame(extra)], ignore_index=True)
    frame["damage_code"] = frame["damage"].map(DAMAGE_CODES).fillna(9).astype(int)
    frame["fire"] = fire
    frame["block"] = [f"{fire}:{int(x // dataset.BLOCK_M)}_{int(y // dataset.BLOCK_M)}"
                      for x, y in zip(frame["x"], frame["y"], strict=True)]
    destroyed = int(inspected["destroyed"].sum())
    summary = {"dins_records": int(len(dins)), "residential_inspected": int(len(inspected)),
               "uninspected_added": len(extra), "footprints": len(polygons),
               "structures": int(len(structures)),
               "eligible_fire": bool(destroyed >= MIN_CLASS
                                     and len(inspected) - destroyed >= MIN_CLASS)}
    if REGISTRY[fire].role == "development":
        summary |= {"destroyed": destroyed,
                    "footprint_match_rate_destroyed": _rate(inspected, 1),
                    "footprint_match_rate_not_destroyed": _rate(inspected, 0)}
    return frame.reset_index(drop=True), structures, summary


def _rate(frame: pd.DataFrame, label: int) -> float:
    part = frame[frame["destroyed"] == label]
    return float(part["has_footprint"].mean()) if len(part) else float("nan")


def static_features(buildings: pd.DataFrame, structures: np.ndarray, dem_path: Path,
                    fuel_path: Path) -> pd.DataFrame:
    """Revision 3 static features, with densities counted over ``structures``."""
    return dataset.static_features(buildings, structures, dem_path, fuel_path)


# --------------------------------------------------------------------------- dynamic
def _goes_area_km2(known: pd.DataFrame) -> float:
    import shapely

    goes = known[dataset.is_goes(known)]
    if not len(goes):
        return 0.0
    unique = {tuple(map(tuple, f)) for f in goes["footprint"]}
    return float(shapely.union_all([shapely.Polygon(f) for f in unique]).area / 1e6)


def _sample_dem(dem, z, xy):
    import rasterio

    rows, cols = rasterio.transform.rowcol(dem.transform, xy[:, 0], xy[:, 1])
    rows, cols = np.asarray(rows), np.asarray(cols)
    inside = (rows >= 0) & (rows < z.shape[0]) & (cols >= 0) & (cols < z.shape[1])
    out = np.full(len(xy), np.nan)
    out[inside] = z[rows[inside], cols[inside]]
    return out


def v4_features(buildings: pd.DataFrame, structures: np.ndarray, detections: pd.DataFrame,
                winds: dataset.Winds, issue: pd.Timestamp, base: pd.DataFrame, dem) -> dict:
    """Revision 4 additions at ``issue`` (``base`` = revision 3 dynamic rows)."""
    from scipy.spatial import cKDTree

    xy = buildings[["x", "y"]].to_numpy()
    known = dataset.known_fire(detections, issue)
    recent = known[known["observed"] >= issue - dataset.RECENT]
    front = recent if len(recent) else known
    out = {}
    area_now = _goes_area_km2(known)
    area_before = _goes_area_km2(dataset.known_fire(detections, issue - timedelta(hours=3)))
    out["log_fire_area_km2"] = np.full(len(xy), np.log1p(area_now))
    out["log_area_ratio_3h"] = np.full(len(xy), np.log((area_now + 1) / (area_before + 1)))

    downwind = np.zeros(len(xy))
    crosswind = np.full(len(xy), dataset.FAR_M / 1000)
    slope = np.full(len(xy), np.nan)
    if len(front):
        fxy = front[["x", "y"]].to_numpy()
        _, nearest = cKDTree(fxy).query(xy)
        u_f, v_f, _, _ = winds.sample(issue, fxy[:, 0], fxy[:, 1])
        speed = np.hypot(u_f, v_f)[nearest]
        ux = np.where(speed > 0, u_f[nearest] / np.maximum(speed, 1e-6), 0.0)
        uy = np.where(speed > 0, v_f[nearest] / np.maximum(speed, 1e-6), 0.0)
        dx, dy = xy[:, 0] - fxy[nearest, 0], xy[:, 1] - fxy[nearest, 1]
        downwind = (dx * ux + dy * uy) / 1000
        crosswind = np.abs(dx * uy - dy * ux) / 1000
        z = dem[1]
        z_building = _sample_dem(dem[0], z, xy)
        z_front = _sample_dem(dem[0], z, fxy[nearest])
        slope = (z_building - z_front) / np.maximum(np.hypot(dx, dy), 100.0)
    out["downwind_km"] = downwind
    out["crosswind_km"] = crosswind
    out["path_slope"] = slope
    out["wind_push"] = base["wind_speed_front"].to_numpy() * base["downwind_cos"].to_numpy()

    goes_recent = recent[dataset.is_goes(recent)]
    frp = np.zeros(len(xy))
    if len(goes_recent):
        power = goes_recent["frp_mw"].astype(float).fillna(0).to_numpy()
        scans = max(goes_recent["observed"].nunique(), 1)
        pairs = cKDTree(xy).sparse_distance_matrix(
            cKDTree(goes_recent[["x", "y"]].to_numpy()), FRP_RADIUS_M, output_type="ndarray")
        if len(pairs):
            frp = np.bincount(pairs["i"], weights=power[pairs["j"]], minlength=len(xy)) / scans
    out["log_frp_near"] = np.log1p(frp)

    inside = dataset.distance_to_known(structures, known) <= 0 if len(known) else \
        np.zeros(len(structures), bool)
    tree = cKDTree(structures)
    neighbours = tree.query_ball_point(xy, SHARE_RADIUS_M)
    out["reached_share_r300"] = np.array([inside[n].mean() if len(n) else 0.0
                                          for n in neighbours])
    return out


# --------------------------------------------------------------------------- build
def build_fire(fire: str, detections_all: pd.DataFrame) -> dict:
    """Write buildings.parquet, detections.pkl and rows.parquet for one fire."""
    import rasterio

    info = REGISTRY[fire]
    paths = inputs(fire)
    out_dir = fire_dir(fire)
    out_dir.mkdir(parents=True, exist_ok=True)
    detections = dataset.attribute_detections(detections_all, fire, ignition=info.discovered,
                                              seed_lonlat=info.origin)
    detections.to_pickle(out_dir / "detections.pkl")
    buildings, structures, summary = build_buildings(fire)
    buildings = static_features(buildings, structures, paths["dem"], paths["fuel"])
    buildings["arrival_observed"] = dataset.arrival_times(buildings, detections)
    buildings.to_parquet(out_dir / "buildings.parquet")
    winds = dataset.Winds(paths["hrrr"], every_hours=2)
    with rasterio.open(paths["dem"]) as source:
        dem = (source, source.read(1).astype(float))
        frames, issues = [], []
        start = pd.Timestamp(info.discovered).ceil("h")
        for h in range(37):
            issue = start + pd.Timedelta(hours=h)
            if not (detections["available"] <= issue).any():
                continue
            base = dataset.dynamic_features(buildings, detections, winds, issue, fire,
                                            ignition=info.discovered)
            extra = v4_features(buildings, structures, detections, winds, issue, base, dem)
            frames.append(base.assign(**extra))
            entry = {"issue_utc": issue.isoformat(), "reached": int(base["reached"].sum()),
                     "at_risk": int((~base["reached"]).sum())}
            if info.role == "development":
                mask = (~base["reached"].to_numpy()) & buildings["inspected"].to_numpy()
                entry["at_risk_inspected_destroyed"] = int(
                    buildings["destroyed"].to_numpy()[mask].sum())
                entry["at_risk_inspected"] = int(mask.sum())
            issues.append(entry)
    rows = pd.concat(frames, ignore_index=True)
    rows.to_parquet(out_dir / "rows.parquet")
    goes = detections[dataset.is_goes(detections)]
    summary |= {"fire": fire, "name": info.name, "role": info.role,
                "discovered_utc": info.discovered.isoformat(), "goes": info.goes,
                "viirs_archive": info.viirs, "landfire": info.landfire,
                "detections_attributed": {s: int(n) for s, n in
                                          detections["source"].value_counts().items()},
                "goes_latency_minutes_median": float(
                    (goes["available"] - goes["observed"]).dt.total_seconds().median() / 60)
                if len(goes) else None,
                "issues": issues}
    (out_dir / "audit.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    return summary
