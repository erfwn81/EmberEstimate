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
NOT_REACHED = 255

FIRES = {
    "palisades": {"name": "Palisades", "role": "development",
                  "where": "Pacific Palisades and the Santa Monica Mountains",
                  "discovered_utc": "2025-01-07T18:30:00+00:00"},
    "eaton": {"name": "Eaton", "role": "test",
              "where": "Altadena and the foothills above Pasadena",
              "discovered_utc": "2025-01-08T02:18:47+00:00"},
}
POPULATIONS = {"dins": "Inspected homes", "regional": "All homes in the area"}
# Score files written by stage3_dynamic.py (Palisades, out-of-fold) and eaton_test.py.
SCORE_FILES = {("palisades", "dins"): "oof_palisades",
               ("palisades", "regional"): "oof_regional_palisades",
               ("eaton", "dins"): "test_eaton",
               ("eaton", "regional"): "test_regional_eaton"}
RANKINGS = {"model": "SD_hgb", "distance": "distance_rank"}
RESULT_MODELS = {"SD_hgb": "Warning model (buildings + fire + wind)",
                 "S_hgb": "Buildings and terrain only",
                 "distance_rank": "Distance to the fire only"}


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


def _paths(fire: str, population: str) -> dict[str, Path]:
    data, suffix = data_dir(), _suffix(population)
    return {"scores": data / f"{SCORE_FILES[(fire, population)]}.parquet",
            "rows": data / f"forecast_rows{suffix}_{fire}.parquet",
            "buildings": data / f"buildings{suffix}_{fire}.parquet",
            "detections": data / f"detections_{fire}.pkl"}


def is_available(fire: str, population: str) -> bool:
    return all(path.exists() for path in _paths(fire, population).values())


def local_label(stamp: pd.Timestamp) -> dict:
    local = stamp.tz_convert(LOCAL_TIME)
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
        populations = [{"key": p, "label": label, "available": is_available(key, p)}
                       for p, label in POPULATIONS.items()]
        fires.append({"key": key, **info, "populations": populations,
                      "available": any(p["available"] for p in populations)})
    return {"fires": fires, "demo": (data_dir() / "DEMO").exists(),
            "rankings": {"model": RESULT_MODELS["SD_hgb"],
                         "distance": RESULT_MODELS["distance_rank"]}}


@lru_cache(maxsize=4)
def replay_bundle(fire: str, population: str) -> dict:
    if (fire, population) not in SCORE_FILES:
        raise KeyError(f"unknown fire/population {fire}/{population}")
    paths = _paths(fire, population)
    missing = [name for name, path in paths.items() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"missing {', '.join(missing)} for {fire}/{population}")

    scores = pd.read_parquet(paths["scores"], columns=["record_id", "issue", *RANKINGS.values()])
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
    for name, column in RANKINGS.items():
        percentile = scores.groupby("issue")[column].rank(pct=True, method="average")
        matrix = np.zeros((n_hours, n_buildings), dtype=np.uint8)
        matrix[hour, column_of] = np.clip(np.ceil(percentile.to_numpy() * 100), 1, 100)
        rankings[name] = _b64(matrix)

    lon, lat = to_lonlat(buildings["x"], buildings["y"])
    goes, viirs = _detections(detections, issues)
    available_at = pd.to_datetime(detections["available"], utc=True)
    known_counts = [int((available_at <= issue).sum()) for issue in issues]
    info = FIRES[fire]
    return {
        "fire": fire, "name": info["name"], "role": info["role"], "population": population,
        "population_label": POPULATIONS[population],
        "hours": [local_label(issue) for issue in issues],
        "buildings": {"id": buildings["record_id"].astype("int64").tolist(),
                      "lon": lon.tolist(), "lat": lat.tolist(),
                      "destroyed": buildings["destroyed"].astype(int).tolist(),
                      "inspected": buildings["inspected"].astype(bool).astype(int).tolist()},
        "reached_at": _b64(reached_at),
        "rankings": rankings,
        "detections": {"goes": goes, "viirs": viirs, "known": known_counts},
        "bounds": [float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max())],
    }


def _detections(detections: pd.DataFrame, issues: pd.DatetimeIndex) -> tuple[list, dict]:
    frame = detections.copy()
    frame["hour"] = _hour_index(pd.to_datetime(frame["available"], utc=True), issues)
    frame = frame[frame["hour"] >= 0].sort_values("hour")

    is_goes = frame["source"].astype(str).str.startswith("goes")
    goes = frame[is_goes]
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

    points = frame[~is_goes]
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
    return {"palisades": palisades, "eaton": eaton, "replication": replication,
            "demo": (data_dir() / "DEMO").exists()}
