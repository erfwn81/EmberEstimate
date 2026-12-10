"""Building tables, static features and forecast-time (dynamic) features.

Rules enforced here (tested in tests/test_active_fire.py):
* a forecast issued at ``t`` reads only detections with ``available <= t`` and the latest
  HRRR run whose initialisation is at least ``HRRR_LATENCY`` before ``t``;
* the outcome (DINS damage) is never an input; the final perimeter is never an input;
* buildings already inside the fire area known at ``t`` are flagged ``reached`` and are not
  scored at ``t``.
"""

import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from . import DESTROYED, EXCLUDED_DAMAGE, FIRES, RESIDENTIAL_PREFIXES

BLOCK_M = 937.5  # same 937.5 m tiles as the Phase 3 imagery blocks
SEEDS_LONLAT = {
    # Eaton: WFIGS attr_InitialLatitude/Longitude. Palisades: WFIGS has no origin, so the
    # seed is the Pacific Palisades locality; the first detection within SEED_RADIUS_M of it
    # after ignition starts the fire's detection cluster.
    "eaton": (-118.10544, 34.19163),
    "palisades": (-118.526, 34.048),
}
SEED_RADIUS_M = 6000.0
LINK_RADIUS_M = 3500.0
HRRR_LATENCY = timedelta(hours=2)
RECENT = timedelta(hours=2)
EMBER_SCALE_M = 1500.0
FAR_M = 20000.0
HRRR_N = np.sin(np.radians(38.5))
HRRR_LON0 = -97.5

STATIC_FEATURES = ["footprint_area_m2", "nn_building_dist_m", "bld_count_r30",
                   "bld_count_r100", "bld_count_r300", "elevation_m", "slope_deg",
                   "slope_r100_deg", "tpi300_m", "northness", "eastness", "dist_wildland_m",
                   "fuel_wildland_r0_30", "fuel_wildland_r30_100", "fuel_wildland_r100_300"]
DYNAMIC_FEATURES = ["log_d_known", "log_d_recent", "approach_m_per_h", "downwind_cos",
                    "log_ember", "wind_speed_front", "gust_building", "hours_since_ignition",
                    "has_viirs"]


# --------------------------------------------------------------------------- buildings
def load_buildings(fire: str, root: Path = Path("data/phase3")) -> pd.DataFrame:
    """Residential, accessible DINS records with their associated footprint."""
    dins = json.loads((root / fire / "dins_all.geojson").read_text())["features"]
    association = json.loads((root / fire / "association.json").read_text())["records"]
    footprints = {
        "ornl_fema_usa_structures":
            json.loads((root / fire / "footprints_usa.json").read_text())["features"],
        "microsoft": json.loads((root / fire / "footprints_ms.json").read_text())["features"]}
    by_inspection = {row["inspection_id"]: row for row in association}
    rows = []
    for feature in dins:
        props = feature["properties"]
        x, y = feature["geometry"]["coordinates"][:2]
        link = by_inspection.get(props["OBJECTID"], {})
        index, source = link.get("footprint_index"), link.get("footprint_source") or ""
        source = "microsoft" if source.startswith("microsoft") else source
        area = np.nan
        if index is not None and source in footprints:
            area = abs(_ring_area(footprints[source][index]["geometry"]["rings"][0]))
        rows.append({"record_id": int(props["OBJECTID"]), "x": float(x), "y": float(y),
                     "structure_type": props["STRUCTURETYPE"], "damage": props["DAMAGE"],
                     "footprint_area_m2": area})
    frame = pd.DataFrame(rows)
    frame["residential"] = frame["structure_type"].str.startswith(RESIDENTIAL_PREFIXES)
    frame = frame[frame["residential"] & ~frame["damage"].isin(EXCLUDED_DAMAGE)].copy()
    frame["destroyed"] = (frame["damage"] == DESTROYED).astype(int)
    frame["block"] = [f"{int(x // BLOCK_M)}_{int(y // BLOCK_M)}"
                      for x, y in zip(frame["x"], frame["y"], strict=True)]
    frame["fire"] = fire
    return frame.reset_index(drop=True)


def _ring_area(ring) -> float:
    xs, ys = np.array(ring, dtype=float).T
    return 0.5 * float(np.dot(xs, np.roll(ys, 1)) - np.dot(ys, np.roll(xs, 1)))


# --------------------------------------------------------------------------- static
def static_features(buildings: pd.DataFrame, footprints_path, dem_path: Path,
                    fuel_path: Path) -> pd.DataFrame:
    """Pre-fire features computable identically for any fire (no assessor data).

    ``footprints_path`` is a USA Structures JSON file, or an (n, 2) array of structure points.
    """
    import rasterio
    from scipy.ndimage import distance_transform_edt, uniform_filter
    from scipy.spatial import cKDTree

    out = buildings.copy()
    xy = out[["x", "y"]].to_numpy()
    if isinstance(footprints_path, np.ndarray):
        centroids = footprints_path
    else:
        centroids = np.array([np.mean(np.array(f["geometry"]["rings"][0])[:-1], axis=0)
                              for f in json.loads(footprints_path.read_text())["features"]])
    tree = cKDTree(centroids)
    for radius in (30, 100, 300):
        out[f"bld_count_r{radius}"] = [len(v) for v in tree.query_ball_point(xy, radius)]
    distance, _ = tree.query(xy, k=2)
    # The nearest centroid is usually the building's own footprint (< 15 m away).
    out["nn_building_dist_m"] = np.where(distance[:, 0] < 15, distance[:, 1], distance[:, 0])

    with rasterio.open(dem_path) as dem:
        z = dem.read(1).astype(float)
        res = dem.res[0]
        rows, cols = rasterio.transform.rowcol(dem.transform, xy[:, 0], xy[:, 1])
    rows, cols = np.clip(rows, 0, z.shape[0] - 1), np.clip(cols, 0, z.shape[1] - 1)
    dzdy, dzdx = np.gradient(z, res)
    slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
    aspect = np.arctan2(-dzdx, dzdy)  # downslope direction measured from north
    out["elevation_m"] = z[rows, cols]
    out["slope_deg"] = slope[rows, cols]
    out["slope_r100_deg"] = uniform_filter(slope, size=int(200 / res) + 1)[rows, cols]
    out["tpi300_m"] = z[rows, cols] - uniform_filter(z, size=int(600 / res) + 1)[rows, cols]
    out["northness"] = np.cos(aspect)[rows, cols]
    out["eastness"] = np.sin(aspect)[rows, cols]

    with rasterio.open(fuel_path) as fuel:
        codes = fuel.read(1)
        fres = fuel.res[0]
        frows, fcols = rasterio.transform.rowcol(fuel.transform, xy[:, 0], xy[:, 1])
    frows = np.clip(frows, 0, codes.shape[0] - 1)
    fcols = np.clip(fcols, 0, codes.shape[1] - 1)
    wildland = (codes >= 101) & (codes <= 204)  # FBFM40 burnable wildland (GR..SB)
    out["dist_wildland_m"] = distance_transform_edt(~wildland, sampling=fres)[frows, fcols]
    yy, xx = np.mgrid[-11:12, -11:12] * fres
    rr = np.hypot(xx, yy)
    for lo, hi in ((0, 30), (30, 100), (100, 300)):
        kernel = ((rr >= lo) & (rr <= max(hi, fres))).astype(float)
        kernel /= kernel.sum()
        from scipy.ndimage import convolve

        share = convolve(wildland.astype(float), kernel, mode="nearest")
        out[f"fuel_wildland_r{lo}_{hi}"] = share[frows, fcols]
    return out


# --------------------------------------------------------------------------- detections
def lonlat_to_utm(lon, lat):
    from rasterio.warp import transform

    xs, ys = transform("EPSG:4326", "EPSG:32611", [lon], [lat])
    return xs[0], ys[0]


def pixel_edges(footprint) -> set:
    """The four edges of a detection's pixel footprint, corners rounded to the metre.

    Neighbouring pixels of one satellite grid share an edge exactly, because their corners are
    projected from the same grid points. Empty for detections without a four-corner footprint.
    """
    if not isinstance(footprint, (list, tuple)) or len(footprint) != 4:
        return set()
    corners = [(round(float(x)), round(float(y))) for x, y in footprint]
    return {tuple(sorted((corners[k], corners[(k + 1) % 4]))) for k in range(4)}


def attribute_detections(detections: pd.DataFrame, fire: str, ignition=None,
                         seed_lonlat=None) -> pd.DataFrame:
    """Causal clustering: a detection joins the fire if it is near the seed, or near a
    detection of that fire that was available no later than itself, or its pixel shares an
    edge with the pixel of such a detection.

    The edge rule (D047) links neighbouring GOES pixels wherever the satellite views the fire
    at a slant: GOES-16 pixels at the 2018 Northern California fires are 3.9 km apart, more
    than LINK_RADIUS_M, which was set on 2.3-2.9 km pixels.
    """
    ignition = FIRES[fire]["ignition"] if ignition is None else ignition
    seed = np.array(lonlat_to_utm(*(SEEDS_LONLAT[fire] if seed_lonlat is None
                                    else seed_lonlat)))
    frame = detections[detections["observed"] >= ignition - timedelta(minutes=30)]
    frame = frame.sort_values("available")
    members: list[np.ndarray] = []
    member_edges: set = set()
    keep = []
    for _available, batch in frame.groupby("available", sort=True):
        points = batch[["x", "y"]].to_numpy()
        edges = [pixel_edges(f) for f in batch["footprint"]] if "footprint" in batch \
            else [set()] * len(batch)
        accepted = np.zeros(len(batch), bool)
        changed = True
        while changed:
            changed = False
            known = np.vstack(members + [points[accepted]]) if (members or accepted.any()) \
                else np.empty((0, 2))
            for i in np.nonzero(~accepted)[0]:
                near_seed = (not members and not accepted.any()
                             and np.hypot(*(points[i] - seed)) <= SEED_RADIUS_M)
                near_fire = len(known) and np.min(np.hypot(*(known - points[i]).T)) \
                    <= LINK_RADIUS_M
                if near_seed or near_fire or edges[i] & member_edges:
                    accepted[i] = True
                    changed = True
                    known = np.vstack([known, points[i]])
                    member_edges |= edges[i]
        if accepted.any():
            members.append(points[accepted])
            keep.extend(batch.index[accepted])
    return detections.loc[keep].assign(fire=fire)


# --------------------------------------------------------------------------- wind
class Winds:
    """HRRR forecast winds cropped on download; earth-relative after rotation."""

    def __init__(self, directory: Path, every_hours: int = 1):
        self.runs = {}
        # Revision 4 uses only runs initialised every ``every_hours`` (even hours) for every
        # fire; other runs in a shared directory are ignored (protocol revision 4, D040).
        self.every_hours = every_hours
        for path in sorted(directory.glob("hrrr_*_f*.npz")):
            with np.load(path) as data:
                init = pd.Timestamp(str(data["init"]))
                self.runs.setdefault(init, {})[int(data["lead_hours"])] = {
                    "u": data["ugrd"], "v": data["vgrd"], "gust": data["gust"],
                    "transform": tuple(data["transform"]), "crs": str(data["crs_wkt"])}

    def run_for(self, issue: pd.Timestamp):
        """Latest allowed run initialised at least HRRR_LATENCY before the issue time."""
        eligible = [init for init in self.runs if init <= issue - HRRR_LATENCY
                    and init.hour % self.every_hours == 0]
        if not eligible:
            raise ValueError(f"No HRRR run available for {issue}")
        return max(eligible)

    def sample(self, issue: pd.Timestamp, x, y):
        """Mean earth-relative (u, v) and max gust over the run's leads at UTM points."""
        from affine import Affine
        from rasterio.warp import transform

        init = self.run_for(issue)
        leads = self.runs[init]
        first = next(iter(leads.values()))
        gx, gy = transform("EPSG:32611", first["crs"], list(map(float, x)), list(map(float, y)))
        lon, _ = transform("EPSG:32611", "EPSG:4326", list(map(float, x)), list(map(float, y)))
        inverse = ~Affine(*first["transform"])
        pixels = np.array([inverse * p for p in zip(gx, gy, strict=True)])
        cols, rows = np.floor(pixels[:, 0]).astype(int), np.floor(pixels[:, 1]).astype(int)
        shape = first["u"].shape
        rows, cols = np.clip(rows, 0, shape[0] - 1), np.clip(cols, 0, shape[1] - 1)
        u = np.mean([lead["u"][rows, cols] for lead in leads.values()], axis=0)
        v = np.mean([lead["v"][rows, cols] for lead in leads.values()], axis=0)
        gust = np.max([lead["gust"][rows, cols] for lead in leads.values()], axis=0)
        return (*rotate_to_earth(u, v, np.array(lon)), gust, init)


def rotate_to_earth(u_grid, v_grid, lon):
    """Lambert-conformal grid-relative winds to earth-relative (HRRR: 38.5N, -97.5)."""
    angle = np.radians(HRRR_N * (lon - HRRR_LON0))
    return (np.cos(angle) * u_grid + np.sin(angle) * v_grid,
            -np.sin(angle) * u_grid + np.cos(angle) * v_grid)


# --------------------------------------------------------------------------- dynamic
def is_goes(frame: pd.DataFrame) -> np.ndarray:
    """GOES pixels (any satellite: goes16, goes17, goes18) as opposed to VIIRS points."""
    return frame["source"].astype(str).str.startswith("goes").to_numpy()


def known_fire(detections: pd.DataFrame, issue: pd.Timestamp) -> pd.DataFrame:
    return detections[detections["available"] <= issue]


def distance_to_known(xy: np.ndarray, known: pd.DataFrame) -> np.ndarray:
    """Distance (m) from each point to the known fire area: GOES pixel footprints and
    VIIRS pixels (radius-buffered points). Zero inside."""
    import shapely
    from scipy.spatial import cKDTree

    best = np.full(len(xy), FAR_M)
    goes = known[is_goes(known)]
    if len(goes):
        unique = {tuple(map(tuple, f)) for f in goes["footprint"]}
        area = shapely.union_all([shapely.Polygon(f) for f in unique])
        best = np.minimum(best, shapely.distance(shapely.points(xy), area))
    viirs = known[~is_goes(known)]
    if len(viirs):
        tree = cKDTree(viirs[["x", "y"]].to_numpy())
        k = min(8, len(viirs))
        distance, index = tree.query(xy, k=k)
        distance, index = distance.reshape(len(xy), k), index.reshape(len(xy), k)
        radius = viirs["radius_m"].to_numpy()[index]
        best = np.minimum(best, np.clip(distance - radius, 0, None).min(axis=1))
    return best


def dynamic_features(buildings: pd.DataFrame, detections: pd.DataFrame, winds: Winds,
                     issue: pd.Timestamp, fire: str, ignition=None) -> pd.DataFrame:
    """Forecast-time features at ``issue`` for every building (reached ones flagged)."""
    from scipy.spatial import cKDTree

    xy = buildings[["x", "y"]].to_numpy()
    known = known_fire(detections, issue)
    out = pd.DataFrame({"record_id": buildings["record_id"].to_numpy(), "issue": issue})
    d_known = distance_to_known(xy, known)
    out["d_known_m"] = d_known
    out["reached"] = d_known <= 0
    recent = known[known["observed"] >= issue - RECENT]
    out["d_recent_m"] = distance_to_known(xy, recent) if len(recent) else FAR_M
    earlier = known_fire(detections, issue - timedelta(hours=3))
    d_before = distance_to_known(xy, earlier) if len(earlier) else np.full(len(xy), FAR_M)
    out["approach_m_per_h"] = (d_before - d_known) / 3.0
    out["log_d_known"] = np.log1p(d_known)
    out["log_d_recent"] = np.log1p(out["d_recent_m"].to_numpy())
    out["has_viirs"] = float((~is_goes(known)).any())
    ignition = FIRES[fire]["ignition"] if ignition is None else ignition
    hours = (issue - ignition).total_seconds() / 3600
    out["hours_since_ignition"] = hours

    front = recent if len(recent) else known
    u_b, v_b, gust_b, init = winds.sample(issue, xy[:, 0], xy[:, 1])
    out["gust_building"] = gust_b
    out["hrrr_init"] = init
    if len(front):
        fxy = front[["x", "y"]].to_numpy()
        tree = cKDTree(fxy)
        _, nearest = tree.query(xy)
        u_f, v_f, _, _ = winds.sample(issue, fxy[:, 0], fxy[:, 1])
        dx, dy = xy[:, 0] - fxy[nearest, 0], xy[:, 1] - fxy[nearest, 1]
        norm = np.hypot(dx, dy) * np.hypot(u_f[nearest], v_f[nearest])
        out["downwind_cos"] = np.where(norm > 0, (dx * u_f[nearest] + dy * v_f[nearest])
                                       / np.where(norm > 0, norm, 1), 0.0)
        out["wind_speed_front"] = np.hypot(u_f, v_f)[nearest]
        # Ember-exposure proxy: recent detections weighted by distance and downwind alignment.
        out["log_ember"] = np.log1p(ember_exposure(xy, fxy, u_f, v_f))
    else:
        out["downwind_cos"] = 0.0
        out["wind_speed_front"] = 0.0
        out["log_ember"] = 0.0
    return out


def ember_exposure(xy, fxy, u_f, v_f) -> np.ndarray:
    """Sum over fire points within 4 scales of exp(-d / scale) * (0.25 + 0.75 cos+), where
    cos is the alignment of the fire-to-building vector with the wind at the fire point."""
    from scipy.spatial import cKDTree

    pairs = cKDTree(xy).sparse_distance_matrix(cKDTree(fxy), 4 * EMBER_SCALE_M,
                                               output_type="ndarray")
    if len(pairs) == 0:
        return np.zeros(len(xy))
    i, j, dist = pairs["i"], pairs["j"], pairs["v"]
    ddx, ddy = xy[i, 0] - fxy[j, 0], xy[i, 1] - fxy[j, 1]
    speed = np.hypot(u_f, v_f)[j]
    cos = (ddx * u_f[j] + ddy * v_f[j]) / np.maximum(dist * speed, 1e-6)
    weight = np.exp(-dist / EMBER_SCALE_M) * (0.25 + 0.75 * np.clip(cos, 0, 1))
    return np.bincount(i, weights=weight, minlength=len(xy))


def load_regional(fire: str, footprints_path: Path, root: Path = Path("data/phase3"),
                  min_area: float = 60.0, min_gap: float = 15.0) -> pd.DataFrame:
    """Protocol revision 3 amendment 1: DINS residential records plus uninspected residential
    USA Structures footprints (labelled not destroyed) in the fixed query box."""
    from scipy.spatial import cKDTree

    dins = load_buildings(fire, root)
    dins["inspected"] = True
    association = json.loads((root / fire / "association.json").read_text())["records"]
    linked = {r["footprint_objectid"] for r in association
              if r.get("footprint_source") == "ornl_fema_usa_structures"}
    all_points = np.array([f["geometry"]["coordinates"][:2] for f in json.loads(
        (root / fire / "dins_all.geojson").read_text())["features"]])
    tree = cKDTree(all_points)
    extra = []
    for feature in json.loads(footprints_path.read_text())["features"]:
        attributes = feature["attributes"]
        if attributes["OCC_CLS"] != "Residential" or attributes["OBJECTID"] in linked:
            continue
        ring = feature["geometry"]["rings"][0]
        area = abs(_ring_area(ring))
        if area < min_area:
            continue
        x, y = np.mean(np.array(ring, float)[:-1], axis=0)
        if tree.query([x, y])[0] <= min_gap:
            continue
        extra.append({"record_id": 10_000_000 + int(attributes["OBJECTID"]), "x": float(x),
                      "y": float(y), "structure_type": "USA Structures residential",
                      "damage": "Uninspected", "footprint_area_m2": area, "residential": True,
                      "destroyed": 0, "fire": fire, "inspected": False,
                      "block": f"{int(x // BLOCK_M)}_{int(y // BLOCK_M)}"})
    return pd.concat([dins, pd.DataFrame(extra)], ignore_index=True)


def arrival_times(buildings: pd.DataFrame, detections: pd.DataFrame) -> np.ndarray:
    """First *observation* time at which each building lies inside the detected fire area
    (diagnostic for lead time; never a model input)."""
    xy = buildings[["x", "y"]].to_numpy()
    arrival = np.full(len(xy), np.datetime64("NaT"), dtype="datetime64[ns]")
    for observed, _ in detections.groupby("observed", sort=True):
        inside = distance_to_known(xy, detections[detections["observed"] <= observed]) <= 0
        fresh = inside & np.isnat(arrival)
        arrival[fresh] = np.datetime64(pd.Timestamp(observed).tz_convert(None))
        if not np.isnat(arrival).any():
            break
    return arrival


def issue_times(fire: str, hours: int = 36) -> list[pd.Timestamp]:
    start = pd.Timestamp(FIRES[fire]["ignition"]).ceil("h")
    return [start + pd.Timedelta(hours=h) for h in range(hours + 1)]


def assemble_rows(fire: str, data: Path = Path("data/active_fire"),
                  population: str = "dins") -> pd.DataFrame:
    """Forecast rows joined to static features, label, block and arrival diagnostics."""
    suffix = "" if population == "dins" else f"_{population}"
    buildings = pd.read_parquet(data / f"buildings{suffix}_{fire}.parquet")
    if "inspected" not in buildings:
        buildings["inspected"] = True
    rows = pd.read_parquet(data / f"forecast_rows{suffix}_{fire}.parquet")
    keep = ["record_id", "x", "y", "block", "destroyed", "damage", "structure_type",
            "inspected", "arrival_observed"] + STATIC_FEATURES
    frame = rows.merge(buildings[keep], on="record_id", how="left", validate="many_to_one")
    arrival = pd.to_datetime(frame["arrival_observed"]).dt.tz_localize("UTC")
    frame["hours_to_arrival"] = (arrival - frame["issue"]).dt.total_seconds() / 3600
    return frame


def viirs_only_reached(frame: pd.DataFrame, detections: pd.DataFrame) -> np.ndarray:
    """Sensitivity at-risk rule: reached only by VIIRS pixels known at the issue time."""
    viirs = detections[~is_goes(detections)]
    reached = np.zeros(len(frame), bool)
    for issue, part in frame.groupby("issue"):
        known = known_fire(viirs, issue)
        if len(known):
            reached[part.index] = distance_to_known(part[["x", "y"]].to_numpy(), known) <= 0
    return reached
