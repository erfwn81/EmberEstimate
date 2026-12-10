"""Load the Phase 4 forecast outputs and pack them for the browser.

The replay bundle is built once per (fire, population) and cached. It is designed so the
browser can play every hour without another request:

* buildings: ids, lon/lat, outcome and whether CAL FIRE inspected them;
* ``reached_at``: for each building, the index of the first hour at which it was inside the
  satellite-detected fire area (255 = never), so "reached at hour i" is ``reached_at <= i``;
* rankings: one uint8 matrix per ranking (hours x buildings) holding the building's risk
  percentile among the homes not yet reached at that hour (1-100, 0 = not ranked);
* detections: GOES-18 pixel outlines and VIIRS points, each tagged with the first hour index
  at which it was available.

Matrices travel as base64 so a 21k-building, 37-hour fire stays about 1 MB per ranking.
"""

from __future__ import annotations

import base64
import json
import os
from datetime import timedelta, timezone
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

LOCAL_TIME = timezone(timedelta(hours=-8), "PST")  # Los Angeles in January, no DST
SUMMER_TIME = timezone(timedelta(hours=-7), "PDT")  # Northern California in July
NOT_REACHED = 255

FIRES = {
    "palisades": {"name": "Palisades", "role": "development",
                  "where": "Pacific Palisades and the Santa Monica Mountains",
                  "discovered_utc": "2025-01-07T18:30:00+00:00", "photos": True},
    "eaton": {"name": "Eaton", "role": "test",
              "where": "Altadena and the foothills above Pasadena",
              "discovered_utc": "2025-01-08T02:18:47+00:00", "photos": True},
    # Protocol revision 5: shown only after its single registered scoring (park_test.py), so
    # the app never reads a Park outcome first.
    "park": {"name": "Park", "role": "test",
             "where": "Cohasset, Forest Ranch and the foothills north of Chico",
             "discovered_utc": "2024-07-24T21:52:43+00:00", "photos": False},
}
TIME_ZONES = {"park": SUMMER_TIME}
POPULATIONS = {"dins": "Inspected homes", "regional": "All homes in the area"}
# Score files written by stage3_dynamic.py (Palisades, out-of-fold) and eaton_test.py.
SCORE_FILES = {("palisades", "dins"): "oof_palisades",
               ("palisades", "regional"): "oof_regional_palisades",
               ("eaton", "dins"): "test_eaton",
               ("eaton", "regional"): "test_regional_eaton",
               ("park", "dins"): "test_r5_park",
               ("park", "regional"): "test_r5_regional_park"}
# Revision-4 scores written by stage_r4.py: Palisades out-of-fold, Eaton from the exploratory
# second look (tuned on all of Palisades). They also carry SD_hgb, S_hgb and distance_rank, so
# they stand in for the revision-3 file where that one is missing.
R4_FILES = {("palisades", "dins"): "oof_r4_palisades",
            ("palisades", "regional"): "oof_r4_regional_palisades",
            ("eaton", "dins"): "test_r4_eaton",
            ("eaton", "regional"): "test_r4_regional_eaton",
            ("park", "dins"): "test_r5_park",
            ("park", "regional"): "test_r5_regional_park"}
# The new model's score column: revision 4 (LA) or revision 5 (Park, trained on both LA fires).
NEW_COLUMN = {"park": "R5_lgbm"}
RESULT_MODELS = {"R4_lgbm": "New model: tuned boosting with vegetation, neighbours and fire shape",
                 "SD_hgb": "Previous model: buildings, live fire detections and wind",
                 "S_hgb": "Buildings and terrain only",
                 "distance_rank": "Distance to the fire only"}
RANKING_LABELS = {"model": "New warning model", "previous": "Previous model",
                  "distance": "Closest to the fire"}
R4_FAMILIES = {"F1": "Vegetation from aerial photos", "F2": "Neighbouring homes already reached",
               "F3": "Fire shape and wind direction"}


def root() -> Path:
    """Repository root; EMBER_ROOT overrides it (tests and demo data)."""
    configured = os.environ.get("EMBER_ROOT")
    return Path(configured) if configured else Path(__file__).resolve().parents[3]


def data_dir() -> Path:
    return root() / "data/active_fire"


def reports_dir() -> Path:
    return root() / "reports/active_fire"


def _suffix(population: str) -> str:
    return "" if population == "dins" else f"_{population}"


def _score_path(fire: str, population: str) -> Path:
    """Revision-3 score file, or the revision-4 file (same baseline columns) if it is missing."""
    data = data_dir()
    for name in (SCORE_FILES[(fire, population)], R4_FILES[(fire, population)]):
        if (data / f"{name}.parquet").exists():
            return data / f"{name}.parquet"
    return data / f"{SCORE_FILES[(fire, population)]}.parquet"


def _r4_path(fire: str, population: str) -> Path:
    return data_dir() / f"{R4_FILES[(fire, population)]}.parquet"


def _paths(fire: str, population: str) -> dict[str, Path]:
    data, suffix = data_dir(), _suffix(population)
    return {"scores": _score_path(fire, population),
            "rows": data / f"forecast_rows{suffix}_{fire}.parquet",
            "buildings": data / f"buildings{suffix}_{fire}.parquet",
            "detections": data / f"detections_{fire}.pkl"}


def is_visible(fire: str) -> bool:
    """Park appears only once its registered test has been scored."""
    return fire != "park" or (reports_dir() / "park_test.json").exists()


def is_available(fire: str, population: str) -> bool:
    return is_visible(fire) and all(path.exists() for path in _paths(fire, population).values())


def score_source(fire: str, population: str) -> str | None:
    """Where the replay's scores come from.

    ``development`` (Palisades, out-of-fold), ``test`` (the registered Eaton test of revision
    3), ``second_look`` (Eaton scored by the revision-4 models after that test, exploratory),
    or None when nothing is built.
    """
    if not is_visible(fire):
        return None
    if FIRES[fire]["role"] == "development":
        return "development" if _score_path(fire, population).exists() else None
    if (data_dir() / f"{SCORE_FILES[(fire, population)]}.parquet").exists():
        return "test"
    return "second_look" if _r4_path(fire, population).exists() else None


def local_label(stamp: pd.Timestamp, fire: str | None = None) -> dict:
    local = stamp.tz_convert(TIME_ZONES.get(fire, LOCAL_TIME))
    return {"utc": stamp.isoformat(),
            "day": local.strftime("%a %-d %b"),
            "time": local.strftime("%-I:%M %p")}


def to_lonlat(x, y) -> tuple[np.ndarray, np.ndarray]:
    from rasterio.warp import transform

    lon, lat = transform("EPSG:32611", "EPSG:4326", list(map(float, x)), list(map(float, y)))
    return np.round(np.asarray(lon), 6), np.round(np.asarray(lat), 6)


def _b64(array: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(array, dtype=np.uint8).tobytes()).decode()


def _hour_index(times: pd.Series, issues: pd.DatetimeIndex) -> np.ndarray:
    """First hour index at which each time is known (-1 if after the last hour)."""
    index = issues.searchsorted(pd.DatetimeIndex(times), side="left")
    return np.where(index < len(issues), index, -1)


def meta() -> dict:
    fires = []
    for key, info in FIRES.items():
        if not is_visible(key):
            continue
        populations = [{"key": p, "label": label, "available": is_available(key, p),
                        "source": score_source(key, p)}
                       for p, label in POPULATIONS.items()]
        fires.append({"key": key, **info, "populations": populations,
                      "available": any(p["available"] for p in populations)})
    demo = (data_dir() / "DEMO").exists()
    return {"fires": fires, "demo": demo, "photos": not demo, "rankings": RANKING_LABELS}


def replay_bundle(fire: str, population: str) -> dict:
    """The replay of one fire and population, rebuilt when any of its input files changes."""
    if (fire, population) not in SCORE_FILES or not is_visible(fire):
        raise KeyError(f"unknown fire/population {fire}/{population}")
    paths = _paths(fire, population)
    missing = [name for name, path in paths.items() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"missing {', '.join(missing)} for {fire}/{population}")
    inputs = [*paths.values(), _r4_path(fire, population)]
    stamp = tuple((str(p), p.stat().st_mtime_ns) for p in inputs if p.exists())
    return _replay_bundle(fire, population, stamp)


replay_bundle.cache_clear = lambda: _replay_bundle.cache_clear()  # used by the tests


@lru_cache(maxsize=4)
def _replay_bundle(fire: str, population: str, stamp: tuple) -> dict:
    paths = _paths(fire, population)

    scores = pd.read_parquet(paths["scores"], columns=["record_id", "issue", "SD_hgb",
                                                        "distance_rank"])
    columns = {"model": "SD_hgb", "distance": "distance_rank"}
    r4_path, new = _r4_path(fire, population), NEW_COLUMN.get(fire, "R4_lgbm")
    if r4_path == paths["scores"]:  # Park: one file holds every ranking
        scores = pd.read_parquet(r4_path, columns=["record_id", "issue", "SD_hgb",
                                                    "distance_rank", new])
        columns = {"model": new, "previous": "SD_hgb", "distance": "distance_rank"}
    elif r4_path.exists():
        r4 = pd.read_parquet(r4_path, columns=["record_id", "issue", new])
        scores["issue"] = pd.to_datetime(scores["issue"], utc=True)
        r4["issue"] = pd.to_datetime(r4["issue"], utc=True)
        scores = scores.merge(r4, on=["record_id", "issue"], how="left", validate="one_to_one")
        columns = {"model": new, "previous": "SD_hgb", "distance": "distance_rank"}
    rows = pd.read_parquet(paths["rows"], columns=["record_id", "issue", "reached"])
    building_columns = ["record_id", "x", "y", "destroyed"]
    available = pd.read_parquet(paths["buildings"]).columns
    if "inspected" in available:
        building_columns.append("inspected")
    buildings = pd.read_parquet(paths["buildings"], columns=building_columns)
    if "inspected" not in buildings:
        buildings["inspected"] = True
    buildings = buildings.sort_values("record_id").reset_index(drop=True)
    detections = pd.read_pickle(paths["detections"])

    issues = pd.DatetimeIndex(sorted(pd.to_datetime(rows["issue"], utc=True).unique()))
    n_hours, n_buildings = len(issues), len(buildings)
    position = pd.Series(np.arange(n_buildings), index=buildings["record_id"].to_numpy())

    # Hour each building was first inside the detected fire area ("reached" only grows).
    reached = rows[rows["reached"]]
    first = pd.to_datetime(reached.groupby("record_id")["issue"].min(), utc=True)
    reached_at = np.full(n_buildings, NOT_REACHED, dtype=np.uint8)
    known = first.index.isin(position.index)
    reached_at[position[first.index[known]].to_numpy()] = issues.searchsorted(
        pd.DatetimeIndex(first[known]))

    # Risk percentile among the homes still at risk, per hour, for each ranking.
    scores["issue"] = pd.to_datetime(scores["issue"], utc=True)
    scores = scores[scores["record_id"].isin(position.index)]
    hour = issues.searchsorted(pd.DatetimeIndex(scores["issue"]))
    column_of = position[scores["record_id"]].to_numpy()
    rankings = {}
    for name, column in columns.items():
        percentile = scores.groupby("issue")[column].rank(pct=True, method="average").to_numpy()
        ok = np.isfinite(percentile)  # a home without a score stays unranked (0)
        matrix = np.zeros((n_hours, n_buildings), dtype=np.uint8)
        matrix[hour[ok], column_of[ok]] = np.clip(np.ceil(percentile[ok] * 100), 1, 100)
        rankings[name] = _b64(matrix)

    lon, lat = to_lonlat(buildings["x"], buildings["y"])
    goes, viirs = _detections(detections, issues)
    available_at = pd.to_datetime(detections["available"], utc=True)
    known_counts = [int((available_at <= issue).sum()) for issue in issues]
    info = FIRES[fire]
    return {
        "fire": fire, "name": info["name"], "role": info["role"], "population": population,
        "population_label": POPULATIONS[population], "source": score_source(fire, population),
        "hours": [local_label(issue, fire) for issue in issues],
        "photos": bool(info.get("photos", True)),
        "buildings": {"id": buildings["record_id"].astype("int64").tolist(),
                      "lon": lon.tolist(), "lat": lat.tolist(),
                      "destroyed": buildings["destroyed"].astype(int).tolist(),
                      "inspected": buildings["inspected"].astype(bool).astype(int).tolist()},
        "reached_at": _b64(reached_at),
        "rankings": rankings,
        "ranking_labels": {name: RANKING_LABELS[name] for name in columns},
        "ranking_models": columns,
        "detections": {"goes": goes, "viirs": viirs, "known": known_counts},
        "bounds": [float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max())],
    }


def _detections(detections: pd.DataFrame, issues: pd.DatetimeIndex) -> tuple[list, dict]:
    frame = detections.copy()
    frame["hour"] = _hour_index(pd.to_datetime(frame["available"], utc=True), issues)
    frame = frame[frame["hour"] >= 0].sort_values("hour")

    goes = frame[frame["source"] == "goes18"]
    seen, rings = set(), []
    for footprint, hour in zip(goes["footprint"], goes["hour"], strict=True):
        key = tuple(map(tuple, footprint))
        if key in seen:  # the same 2 km pixel burns in many 5-minute scans
            continue
        seen.add(key)
        rings.append((int(hour), key))
    goes_out = []
    if rings:
        xs = [p[0] for _, ring in rings for p in ring]
        ys = [p[1] for _, ring in rings for p in ring]
        lon, lat = to_lonlat(xs, ys)
        start = 0
        for hour, ring in rings:
            end = start + len(ring)
            goes_out.append({"t": hour, "ring": [[float(a), float(b)] for a, b in
                                                 zip(lon[start:end], lat[start:end], strict=True)]})
            start = end

    points = frame[frame["source"] != "goes18"]
    if len(points):
        lon, lat = to_lonlat(points["x"], points["y"])
    else:
        lon, lat = np.array([]), np.array([])
    viirs = {"t": points["hour"].astype(int).tolist(), "lon": lon.tolist(), "lat": lat.tolist()}
    return goes_out, viirs


# --------------------------------------------------------------------------- results
def _read_json(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def _utc(value) -> str:
    stamp = pd.Timestamp(value)
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.isoformat()


def _model_summary(report: dict | None) -> dict | None:
    if not report or "models" not in report:
        return None
    models = {}
    for column, label in RESULT_MODELS.items():
        model = report["models"].get(column)
        if not model:
            continue
        per_hour = [{"utc": _utc(row["issue"]), "auc": row.get("roc_auc")}
                    for row in model.get("per_issue", [])]
        models[column] = {"label": label, "auc": model.get("macro_roc_auc"),
                          "recall10": model.get("macro_recall_at_10pct"), "per_hour": per_hour}
    return {"buildings": report.get("buildings"),
            "hours_scored": len(report.get("eligible_issues", [])), "models": models}


def results() -> dict:
    reports = reports_dir()
    palisades = {p: _model_summary(_read_json(reports / f"stage3_palisades{_suffix(p)}.json"))
                 for p in POPULATIONS}
    eaton_report = _read_json(reports / "eaton_test.json")
    eaton = None
    if eaton_report:
        eaton = {p: _model_summary(eaton_report.get("populations", {}).get(p))
                 for p in POPULATIONS}
        primary = eaton_report.get("primary_result")
        if primary:
            eaton["primary"] = {"difference": primary.get("difference"),
                                "ci95": primary.get("ci95"),
                                "supported": primary.get("supported")}
    stage1 = _read_json(reports / "stage1_static.json")
    replication = None
    if stage1:
        logistic = stage1.get("stage1_gate", {}).get("replication", {}).get("logistic")
        if logistic:
            replication = {"ours": logistic["ours"], "published": logistic["published_mean"]}
    r4 = {p: _r4_section(_read_json(reports / f"r4_{p}.json"),
                         _read_json(reports / f"r4_{p}_secondary.json")) for p in POPULATIONS}
    return {"palisades": palisades, "eaton": eaton, "replication": replication, "r4": r4,
            "park": _park_section(_read_json(reports / "park_test.json")),
            "demo": (data_dir() / "DEMO").exists()}


def _park_section(report: dict | None) -> dict | None:
    """Protocol revision 5: the Park Fire, scored once by models trained on both LA fires."""
    if not report:
        return None
    out = {"protocol": report.get("protocol"), "scored_at_utc": report.get("scored_at_utc")}
    for population in POPULATIONS:
        section = report.get("populations", {}).get(population)
        if not section:
            out[population] = None
            continue
        models = dict(section.get("models", {}))
        if "R5_lgbm" in models:  # the UI keys the new model as R4_lgbm (same recipe)
            models["R4_lgbm"] = models.pop("R5_lgbm")
        footprint_free = {key: models.get(column, {}).get("macro_roc_auc")
                          for key, column in (("model", "R5_lgbm_noFP"),
                                              ("previous", "SD_hgb_noFP"))}
        out[population] = {
            "evaluable": bool(section.get("evaluable")),
            "eligible_hours": len(section.get("eligible_issues", [])),
            "hours_scored": section.get("issues_scored"),
            "buildings": section.get("buildings"),
            "summary": _model_summary(section | {"models": models}) if models else None,
            "primary": section.get("primary_like"), "vs_distance": section.get("vs_distance"),
            "footprint_free": section.get("footprint_free"),
            "footprint_free_auc": footprint_free,
            "imputed_footprint_share": section.get("imputed_footprint_area_share")}
    return out


def _difference(section: dict, column: str, base: str = "SD_hgb") -> dict | None:
    """Macro AUC difference ``column - base`` with its block-bootstrap interval."""
    models = section.get("models", {})
    boot = section.get("bootstrap", {}).get(f"roc_auc_vs_{base}", {}).get(f"{column}_minus_{base}")
    if column not in models or base not in models or not boot:
        return None
    low, high = boot["ci95"]
    return {"difference": models[column]["macro_roc_auc"] - models[base]["macro_roc_auc"],
            "ci95": [low, high], "share_above_zero": boot.get("share_above_zero"),
            "supported": bool(low > 0)}


def _secondary(secondary: dict | None, section: str) -> dict | None:
    """R4-LGBM minus the distance ranking (registered secondary; r4_secondary.py)."""
    entry = (secondary or {}).get(section, {}).get("roc_auc")
    if not entry:
        return None
    return {"difference": entry["difference"], "ci95": entry["ci95"],
            "share_above_zero": entry.get("share_above_zero"),
            "supported": bool(entry["ci95"][0] > 0)}


def _r4_section(report: dict | None, secondary: dict | None = None) -> dict | None:
    """Protocol revision 4: development (Palisades out-of-fold) and the exploratory transfers."""
    if not report or "development" not in report:
        return None
    dev = report["development"]
    models = dev.get("models", {})
    ablation = None
    if "R4_hgb" in models:
        full = models["R4_hgb"]["macro_roc_auc"]
        rows = []
        for family, label in R4_FAMILIES.items():
            without = models.get(f"R4_hgb_no{family}", {}).get("macro_roc_auc")
            rows.append({"family": family, "label": label, "without": without,
                         "gain": None if without is None else full - without})
        ablation = {"previous": models.get("SD_hgb", {}).get("macro_roc_auc"), "all": full,
                    "rows": rows}
    tuned = [{"fold": row["fold"], "inner_score": row["inner_score"], **row["params"]}
             for row in dev.get("tuned_per_fold", [])]
    out = {"palisades": _model_summary(dev), "primary": _difference(dev, "R4_lgbm"),
           "same_learner": _difference(dev, "R4_hgb"), "ablation": ablation, "tuned": tuned,
           "evaluation": dev.get("evaluation"), "eaton": None, "eaton_primary": None,
           "reverse": None, "vs_distance": _secondary(secondary, "development"),
           "eaton_vs_distance": _secondary(secondary, "eaton_second_look")}
    if report.get("eaton_second_look"):
        out["eaton"] = _model_summary(report["eaton_second_look"])
        out["eaton_primary"] = _difference(report["eaton_second_look"], "R4_lgbm")
    if report.get("reverse_transfer"):
        out["reverse"] = _model_summary(report["reverse_transfer"])
    return out


# --------------------------------------------------------------------------- data page
SOURCES = [
    {"name": "CAL FIRE damage inspections (DINS)", "provider": "CAL FIRE", "what": "Damage class "
     "of every inspected structure", "resolution": "one point per structure", "time": "after the "
     "fire (Jan-Feb 2025)", "use": "Outcome label only (destroyed = more than 50% damage)",
     "license": "Public view; reuse terms unconfirmed, so derived results stay local"},
    {"name": "USA Structures", "provider": "ORNL / FEMA", "what": "Building footprints",
     "resolution": "footprint polygons", "time": "before the fire", "use": "Building size and "
     "density; the regional (all homes) population", "license": "Public"},
    {"name": "GOES-18 fire detections (FDCC)", "provider": "NOAA", "what": "Fire pixels from a "
     "geostationary satellite", "resolution": "about 2 km, every 5 minutes", "time": "during the "
     "fire, with delivery delay", "use": "Where the fire was known to be at each hour",
     "license": "Public domain"},
    {"name": "VIIRS active fires (I-band)", "provider": "NOAA / NASA", "what": "Hot spots from "
     "polar-orbiting satellites (S-NPP, NOAA-20, NOAA-21)", "resolution": "375 m, a few passes "
     "per day", "time": "during the fire, with delivery delay", "use": "Sharper fire locations "
     "when a pass is available", "license": "Public domain"},
    {"name": "HRRR weather forecasts", "provider": "NOAA", "what": "10 m wind and surface gust",
     "resolution": "3 km, hourly runs", "time": "runs issued at least 2 h before each forecast",
     "use": "Wind speed, gusts and whether a home is downwind of the fire",
     "license": "Public domain"},
    {"name": "3DEP elevation", "provider": "USGS", "what": "Terrain height", "resolution": "10 m",
     "time": "before the fire", "use": "Elevation, slope, aspect, ridge or valley position",
     "license": "Public domain"},
    {"name": "LANDFIRE FBFM40", "provider": "USGS / USFS", "what": "Wildland fuel types",
     "resolution": "30 m", "time": "2024 edition", "use": "Distance to wildland and fuel shares "
     "around each home", "license": "Public domain"},
    {"name": "NAIP aerial photos", "provider": "USDA", "what": "Colour and near-infrared aerial "
     "photos", "resolution": "60 cm (read at 2.5 m for vegetation)", "time": "May 2024 (before "
     "the fire)", "use": "Greenery around each home (new model) and the before photo in the app",
     "license": "Public domain"},
    {"name": "Emergency response imagery", "provider": "NOAA NGS", "what": "Colour aerial photos",
     "resolution": "about 7.5 cm", "time": "28 January 2025 (after the fire)", "use": "After "
     "photo of each home in the app", "license": "Public domain"},
]

FEATURE_INFO = {
    "footprint_area_m2": ("Building", "m²", "Footprint area of the building"),
    "nn_building_dist_m": ("Building", "m", "Distance to the nearest other building"),
    "bld_count_r30": ("Building", "count", "Buildings within 30 m"),
    "bld_count_r100": ("Building", "count", "Buildings within 100 m"),
    "bld_count_r300": ("Building", "count", "Buildings within 300 m"),
    "elevation_m": ("Terrain", "m", "Ground elevation"),
    "slope_deg": ("Terrain", "°", "Slope at the building"),
    "slope_r100_deg": ("Terrain", "°", "Mean slope within about 100 m"),
    "tpi300_m": ("Terrain", "m", "Height above the 300 m neighbourhood (ridge > 0, valley < 0)"),
    "northness": ("Terrain", "-1..1", "How much the slope faces north"),
    "eastness": ("Terrain", "-1..1", "How much the slope faces east"),
    "dist_wildland_m": ("Vegetation", "m", "Distance to the nearest wildland fuel cell"),
    "fuel_wildland_r0_30": ("Vegetation", "share", "Wildland fuel share within 30 m"),
    "fuel_wildland_r30_100": ("Vegetation", "share", "Wildland fuel share 30-100 m away"),
    "fuel_wildland_r100_300": ("Vegetation", "share", "Wildland fuel share 100-300 m away"),
    "log_d_known": ("Fire now", "log m", "Distance to the nearest fire detection known so far"),
    "log_d_recent": ("Fire now", "log m", "Distance to the nearest detection of the last 2 h"),
    "approach_m_per_h": ("Fire now", "m/h", "How fast the fire front is closing in"),
    "downwind_cos": ("Weather", "-1..1", "1 = the home is straight downwind of the fire"),
    "log_ember": ("Weather", "log", "Ember exposure: nearby fire weighted by wind alignment"),
    "wind_speed_front": ("Weather", "m/s", "Forecast 10 m wind speed at the fire front"),
    "gust_building": ("Weather", "m/s", "Forecast surface gust at the home"),
    "hours_since_ignition": ("Fire now", "h", "Hours since the fire was reported"),
    "has_viirs": ("Fire now", "0/1", "A VIIRS pass has been received yet"),
}
# Added by protocol revision 4 (only the new model uses them).
R4_FEATURE_INFO = {
    "ndvi_r0_30": ("Greenery", "NDVI", "How green the ground is within 30 m (aerial photo, 2024)"),
    "ndvi_r30_100": ("Greenery", "NDVI", "How green the ground is 30-100 m away"),
    "veg_r0_30": ("Greenery", "share", "Share of green vegetation within 30 m (NDVI above 0.3)"),
    "veg_r30_100": ("Greenery", "share", "Share of green vegetation 30-100 m away"),
    "reached_r100": ("Neighbours", "count", "Homes within 100 m the fire has already reached"),
    "reached_share_r300": ("Neighbours", "share", "Share of homes within 300 m already reached"),
    "log_d_reached": ("Neighbours", "log m", "Distance to the nearest home already reached"),
    "newly_reached_r500": ("Neighbours", "count", "Homes within 500 m reached in the last 2 hours"),
    "log_fire_points": ("Fire shape", "log count", "How many fire detections are known so far"),
    "upwind_points_3km": ("Fire shape", "count", "Fire detections within 3 km upwind of the home"),
    "along_wind_m": ("Fire shape", "m", "How far downwind of the nearest fire the home sits "
                     "(negative = upwind)"),
    "cross_wind_m": ("Fire shape", "m", "Sideways distance from the nearest fire's downwind line"),
}


def _block_ring(block: str) -> list[list[float]]:
    bx, by = (int(v) for v in block.split("_"))
    xs = [bx * 937.5, (bx + 1) * 937.5, (bx + 1) * 937.5, bx * 937.5, bx * 937.5]
    ys = [by * 937.5, by * 937.5, (by + 1) * 937.5, (by + 1) * 937.5, by * 937.5]
    lon, lat = to_lonlat(xs, ys)
    return [[float(a), float(b)] for a, b in zip(lon, lat, strict=True)]


def _population_summary(fire: str, population: str) -> dict | None:
    paths = _paths(fire, population)
    if not (paths["buildings"].exists() and paths["rows"].exists()):
        return None
    buildings = pd.read_parquet(paths["buildings"])
    rows = pd.read_parquet(paths["rows"], columns=["record_id", "issue", "reached"])
    inspected = buildings["inspected"].astype(bool) if "inspected" in buildings else \
        pd.Series(True, index=buildings.index)
    labelled = buildings[inspected]
    issues = sorted(pd.to_datetime(rows["issue"], utc=True).unique())
    first = rows[pd.to_datetime(rows["issue"], utc=True) == issues[0]]
    at_risk = first[~first["reached"]]["record_id"]
    destroyed = buildings.set_index("record_id")["destroyed"]
    damage = (labelled["damage"].value_counts().to_dict() if "damage" in labelled else {})
    return {"homes": int(len(buildings)), "inspected": int(inspected.sum()),
            "destroyed": int(labelled["destroyed"].sum()),
            "not_destroyed": int(len(labelled) - labelled["destroyed"].sum()),
            "damage": {str(k): int(v) for k, v in damage.items()},
            "blocks": int(buildings["block"].nunique()) if "block" in buildings else 0,
            "hours": len(issues), "first_hour": local_label(pd.Timestamp(issues[0]), fire),
            "last_hour": local_label(pd.Timestamp(issues[-1]), fire),
            "at_risk_first_hour": int(len(at_risk)),
            "at_risk_first_hour_destroyed": int(destroyed.reindex(at_risk).fillna(0).sum()),
            "rows": int(len(rows))}


def _split(fire: str = "palisades") -> dict | None:
    """Reproduce the spatial cross-validation folds used for the out-of-fold Palisades scores."""
    from sklearn.model_selection import GroupKFold

    path = _score_path(fire, "dins")
    if not path.exists():
        return None
    if "block" not in pd.read_parquet(path).columns:
        return None
    frame = pd.read_parquet(path, columns=["record_id", "block", "destroyed"])
    fold_of_block = {}
    for fold, (_, test) in enumerate(GroupKFold(n_splits=5).split(frame, groups=frame["block"])):
        for block in frame["block"].iloc[test].unique():
            fold_of_block[block] = fold + 1
    homes = frame.drop_duplicates("record_id")
    homes = homes.assign(fold=homes["block"].map(fold_of_block))
    folds = []
    for fold, part in homes.groupby("fold"):
        folds.append({"fold": int(fold), "blocks": int(part["block"].nunique()),
                      "homes": int(len(part)), "destroyed": int(part["destroyed"].sum()),
                      "rows": int(frame["block"].map(fold_of_block).eq(fold).sum())})
    per_block = homes.groupby("block").agg(homes=("record_id", "size"),
                                           destroyed=("destroyed", "sum"))
    blocks = [{"block": block, "fold": fold_of_block[block], "homes": int(row.homes),
               "destroyed": int(row.destroyed), "ring": _block_ring(block)}
              for block, row in per_block.iterrows()]
    return {"folds": folds, "blocks": blocks}


def _feature_rows(path: Path, info: dict, new: bool) -> list[dict]:
    """Median by outcome and single-feature AUC on the scored (eligible) Palisades hours."""
    from sklearn.metrics import roc_auc_score

    from emberestimate.active_fire.modeling import eligible_issues

    if not path.exists():
        return []
    available = set(pd.read_parquet(path).columns)
    columns = [c for c in info if c in available]
    if not columns or "destroyed" not in available:
        return []
    frame = pd.read_parquet(path, columns=["issue", "destroyed", *columns])
    frame = frame[frame["issue"].isin(eligible_issues(frame))]
    y = frame["destroyed"].to_numpy()
    table = []
    for column in columns:
        group, unit, text = info[column]
        values = frame[column].astype(float)
        ok = values.notna().to_numpy()
        auc = float(roc_auc_score(y[ok], values[ok])) if ok.sum() and len(set(y[ok])) == 2 else None
        table.append({"name": column, "group": group, "unit": unit, "description": text,
                      "missing": float(1 - ok.mean()),
                      "median_destroyed": _round(values[y == 1].median()),
                      "median_survived": _round(values[y == 0].median()),
                      "auc": auc, "new": new})
    return table


def _feature_table() -> list[dict]:
    return (_feature_rows(_score_path("palisades", "dins"), FEATURE_INFO, False)
            + _feature_rows(_r4_path("palisades", "dins"), R4_FEATURE_INFO, True))


def _round(value) -> float | None:
    if value is None or not np.isfinite(value):
        return None
    return float(f"{value:.3g}")


def _hour_table() -> list[dict]:
    path = _score_path("palisades", "dins")
    if not path.exists():
        return []
    report = _read_json(reports_dir() / "stage3_palisades.json")
    r4_report = (_read_json(reports_dir() / "r4_dins.json") or {}).get("development")
    frame = pd.read_parquet(path, columns=["issue", "destroyed"])
    counts = frame.groupby("issue")["destroyed"].agg(["size", "sum"]).sort_index()
    auc = {}
    for source, names in ((report, ("SD_hgb", "distance_rank")), (r4_report, ("R4_lgbm",))):
        for column in names:
            for row in (source or {}).get("models", {}).get(column, {}).get("per_issue", []):
                auc.setdefault(_utc(row["issue"]), {})[column] = row.get("roc_auc")
    table = []
    for issue, row in counts.iterrows():
        stamp = pd.Timestamp(issue)
        stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp
        key = stamp.isoformat()
        destroyed, size = int(row["sum"]), int(row["size"])
        table.append({"hour": local_label(stamp), "ahead": size, "destroyed": destroyed,
                      "eligible": destroyed >= 50 and size - destroyed >= 50,
                      "auc_new": auc.get(key, {}).get("R4_lgbm"),
                      "auc_model": auc.get(key, {}).get("SD_hgb"),
                      "auc_distance": auc.get(key, {}).get("distance_rank")})
    return table


def _sample_rows(n: int = 12) -> dict:
    path = _score_path("palisades", "dins")
    if not path.exists():
        return {"columns": [], "rows": [], "score_model": None}
    available = set(pd.read_parquet(path).columns)
    columns = [c for c in FEATURE_INFO if c in available]
    keys = [c for c in ("record_id",) if c in available]
    frame = pd.read_parquet(path, columns=[*keys, "issue", "destroyed", "SD_hgb", *columns])
    score = "SD_hgb"
    r4_path = _r4_path("palisades", "dins")
    if keys and r4_path.exists():
        r4 = pd.read_parquet(r4_path, columns=["record_id", "issue", "R4_lgbm"])
        frame["issue"] = pd.to_datetime(frame["issue"], utc=True)
        r4["issue"] = pd.to_datetime(r4["issue"], utc=True)
        frame = frame.merge(r4, on=["record_id", "issue"], how="left")
        if frame["R4_lgbm"].notna().all():
            score = "R4_lgbm"
    sample = frame.sample(n=min(n, len(frame)), random_state=3).sort_values("issue")
    rows = []
    for _, row in sample.iterrows():
        stamp = pd.Timestamp(row["issue"])
        stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp
        label = local_label(stamp)
        rows.append({"hour": f"{label['day']} {label['time']}",
                     "values": [_round(float(row[c])) if pd.notna(row[c]) else None
                                for c in columns],
                     "score": _round(float(row[score])), "destroyed": int(row["destroyed"])})
    return {"columns": columns, "rows": rows, "score_model": score}


def _gallery(per_class: int = 3) -> list[dict]:
    """A few inspected homes per fire and outcome, as indices into the replay's building list."""
    picks = []
    for fire in FIRES:
        path = _paths(fire, "dins")["buildings"]
        if not path.exists() or not FIRES[fire].get("photos", True) or not is_visible(fire):
            continue
        buildings = pd.read_parquet(path, columns=["record_id", "destroyed"])
        buildings = buildings.sort_values("record_id").reset_index(drop=True)
        rng = np.random.default_rng(11)
        for outcome in (1, 0):
            candidates = np.flatnonzero(buildings["destroyed"].to_numpy() == outcome)
            for index in rng.choice(candidates, size=min(per_class, len(candidates)),
                                    replace=False):
                picks.append({"fire": fire, "name": FIRES[fire]["name"], "population": "dins",
                              "index": int(index), "destroyed": outcome})
    return picks


@lru_cache(maxsize=1)
def _data_summary_cached(stamp: tuple) -> dict:
    fires = {}
    for fire, info in FIRES.items():
        if not is_visible(fire):
            continue
        fires[fire] = {"name": info["name"], "role": info["role"], "where": info["where"],
                       "populations": {p: _population_summary(fire, p) for p in POPULATIONS}}
    return {"sources": SOURCES, "fires": fires, "split": _split(), "features": _feature_table(),
            "hours": _hour_table(), "sample": _sample_rows(), "gallery": _gallery(),
            "demo": (data_dir() / "DEMO").exists()}


def data_summary() -> dict:
    """Tables for the Data page; recomputed when any input file changes."""
    files = sorted(data_dir().glob("*.parquet")) + [reports_dir() / "stage3_palisades.json",
                                                    reports_dir() / "r4_dins.json",
                                                    reports_dir() / "park_test.json"]
    stamp = tuple((str(f), f.stat().st_mtime) for f in files if f.exists())
    return _data_summary_cached(stamp)
