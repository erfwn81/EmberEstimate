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

Two sources of forecasts are understood. The revision 4 multi-fire outputs
(data/active_fire/multi/<fire>/, every registry fire, leave-one-fire-out scores) are used when
present; otherwise the revision 3 Palisades/Eaton files (the "legacy" layout) are read.
"""

from __future__ import annotations

import base64
import json
import os
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from emberestimate.active_fire.fires import REGISTRY

LOCAL_TIME = ZoneInfo("America/Los_Angeles")  # PST or PDT, whichever applied that day
NOT_REACHED = 255
NOT_INSPECTED = 9
DAMAGE_LABELS = {0: "No damage", 1: "Affected (1-10%)", 2: "Minor (10-25%)",
                 3: "Major (25-50%)", 4: "Destroyed (>50%)", NOT_INSPECTED: "Not inspected"}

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
MULTI_POPULATION = {"dins": "inspected", "regional": "regional"}
MULTI_LABELS = {"distance": "Distance to the fire only",
                "R3_palisades": "Earlier model (Palisades only)",
                "R3_pooled": "Earlier features, all fires",
                "V4_logistic": "New model, logistic",
                "V4_hgb": "New model, boosted trees",
                "V4_ensemble": "New model (average of both)"}
# The earlier (revision 3) model, trained on Palisades alone: on Palisades its scores are out of
# fold (neighbourhood blocks), on every other fire it never saw the fire.
EARLIER = "R3_palisades"
EARLIER_TRAINED_ON = "palisades"
RANKING_LABELS = {"model": "New model, trained on other fires (it never saw this one)",
                  "earlier": "Earlier model, trained on the Palisades fire only",
                  "distance": "Distance to the fire only"}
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


def multi_dir() -> Path:
    return data_dir() / "multi"


def _multi_paths(fire: str, population: str) -> dict[str, Path]:
    directory = multi_dir() / fire
    return {"scores": directory / f"scores_{MULTI_POPULATION[population]}.parquet",
            "rows": directory / "rows.parquet", "buildings": directory / "buildings.parquet",
            "detections": directory / "detections.pkl"}


def source(fire: str, population: str) -> str | None:
    """'multi' (revision 4), 'legacy' (revision 3 files) or None if nothing is built."""
    if fire in REGISTRY and population in MULTI_POPULATION and all(
            p.exists() for p in _multi_paths(fire, population).values()):
        return "multi"
    if (fire, population) in SCORE_FILES and all(
            p.exists() for p in _paths(fire, population).values()):
        return "legacy"
    return None


def is_available(fire: str, population: str) -> bool:
    return source(fire, population) is not None


def selected_model() -> str:
    report = _read_json(reports_dir() / "multifire_development_regional.json") or {}
    return report.get("selected_model") or "V4_ensemble"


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


def _fire_info(key: str, mode: str | None) -> dict:
    """Name, role and place of a fire for the app (registry first, revision 3 otherwise)."""
    if key in REGISTRY and (mode == "multi" or key not in FIRES):
        fire = REGISTRY[key]
        january = fire.discovered.year == 2025
        group = "test" if fire.role == "test" else ("january" if january else "earlier")
        return {"name": fire.name, "role": fire.role, "year": fire.year, "group": group,
                "where": f"{fire.county} County, {fire.discovered:%B %Y}",
                "discovered_utc": fire.discovered.isoformat()}
    info = FIRES[key]
    return info | {"year": 2025, "group": "january"}


def meta() -> dict:
    fires = []
    studied = [k for k, fire in REGISTRY.items() if fire.role != "excluded"]
    if any(source(k, p) == "multi" for k in studied for p in POPULATIONS):
        # Fires with forecasts, plus the test fire (shown locked until it is scored once).
        keys = [k for k in studied if REGISTRY[k].role == "test"
                or any(source(k, p) for p in POPULATIONS)]
    else:
        keys = list(FIRES)
    for key in keys:
        modes = {p: source(key, p) for p in POPULATIONS}
        mode = "multi" if "multi" in modes.values() else ("legacy" if any(modes.values())
                                                           else None)
        populations = [{"key": p, "label": label, "available": modes[p] is not None}
                       for p, label in POPULATIONS.items()]
        fires.append({"key": key, **_fire_info(key, mode), "populations": populations,
                      "available": any(p["available"] for p in populations)})
    fires.sort(key=lambda f: f["discovered_utc"], reverse=True)
    multi = any(f["available"] and f["key"] in REGISTRY and source(f["key"], "regional")
                == "multi" for f in fires)
    model_label = (MULTI_LABELS.get(selected_model(), "New model") + ", trained on other fires"
                   if multi else RESULT_MODELS["SD_hgb"])
    rankings = {"model": model_label, "distance": RESULT_MODELS["distance_rank"]}
    if multi:
        rankings["earlier"] = RANKING_LABELS["earlier"]
    return {"fires": fires, "demo": (data_dir() / "DEMO").exists(), "rankings": rankings}


@lru_cache(maxsize=6)
def replay_bundle(fire: str, population: str) -> dict:
    if population not in POPULATIONS or (fire not in REGISTRY and fire not in FIRES):
        raise KeyError(f"unknown fire/population {fire}/{population}")
    mode = source(fire, population)
    if mode is None:
        known = (fire, population) in SCORE_FILES
        paths = _paths(fire, population) if known else _multi_paths(fire, population)
        missing = [name for name, path in paths.items() if not path.exists()]
        raise FileNotFoundError(f"missing {', '.join(missing)} for {fire}/{population}")

    if mode == "multi":
        paths = _multi_paths(fire, population)
        rankings_columns = {"model": selected_model(), "distance": "distance"}
        if EARLIER in _parquet_columns(paths["scores"]):
            rankings_columns = {"model": selected_model(), "earlier": EARLIER,
                                "distance": "distance"}
    else:
        paths = _paths(fire, population)
        rankings_columns = RANKINGS
    scores = pd.read_parquet(paths["scores"],
                             columns=["record_id", "issue", *rankings_columns.values()])
    available = pd.read_parquet(paths["buildings"]).columns
    building_columns = ["record_id", "x", "y", "destroyed"] + [
        c for c in ("inspected", "damage_code", "damage") if c in available]
    buildings = pd.read_parquet(paths["buildings"], columns=building_columns)
    if "inspected" not in buildings:
        buildings["inspected"] = True
    buildings["inspected"] = buildings["inspected"].astype(bool)
    if mode == "multi" and population == "dins":
        buildings = buildings[buildings["inspected"]]
    buildings = buildings.sort_values("record_id").reset_index(drop=True)
    damage = _damage_codes(buildings)
    rows = pd.read_parquet(paths["rows"], columns=["record_id", "issue", "reached"])
    rows = rows[rows["record_id"].isin(buildings["record_id"])]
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
    for name, column in rankings_columns.items():
        percentile = scores.groupby("issue")[column].rank(pct=True, method="average")
        matrix = np.zeros((n_hours, n_buildings), dtype=np.uint8)
        matrix[hour, column_of] = np.clip(np.ceil(percentile.to_numpy() * 100), 1, 100)
        rankings[name] = _b64(matrix)

    lon, lat = to_lonlat(buildings["x"], buildings["y"])
    goes, viirs = _detections(detections, issues)
    available_at = pd.to_datetime(detections["available"], utc=True)
    known_counts = [int((available_at <= issue).sum()) for issue in issues]
    info = _fire_info(fire, mode)
    return {
        "fire": fire, "name": info["name"], "role": info["role"], "population": population,
        "population_label": POPULATIONS[population], "source": mode,
        "model_label": MULTI_LABELS.get(rankings_columns["model"], RESULT_MODELS["SD_hgb"]),
        **_ranking_choice(fire, rankings_columns),
        "hours": [local_label(issue) for issue in issues],
        "buildings": {"id": buildings["record_id"].astype("int64").tolist(),
                      "lon": lon.tolist(), "lat": lat.tolist(),
                      "destroyed": buildings["destroyed"].astype(int).tolist(),
                      "inspected": buildings["inspected"].astype(int).tolist(),
                      "damage": damage.tolist()},
        "damage_labels": {str(k): v for k, v in DAMAGE_LABELS.items()},
        "reached_at": _b64(reached_at),
        "rankings": rankings,
        "detections": {"goes": goes, "viirs": viirs, "known": known_counts},
        "bounds": [float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max())],
    }


def _parquet_columns(path: Path) -> list[str]:
    import pyarrow.parquet as pq

    return pq.read_schema(path).names


def _ranking_choice(fire: str, rankings_columns: dict[str, str]) -> dict:
    """Labels of the rankings a bundle carries and the one the pages open on.

    A fire opens on the model that learned from that fire when there is one (the earlier model
    on Palisades, scored out of fold by neighbourhood), otherwise on the new multi-fire model,
    which never saw the fire it is shown on (D045).
    """
    if "earlier" not in rankings_columns:
        return {}
    labels = dict(RANKING_LABELS)
    note = None
    default = "model"
    if fire == EARLIER_TRAINED_ON:
        labels["earlier"] = ("Earlier model, trained on other neighbourhoods of this fire "
                             "(scored out of fold)")
        default = "earlier"
        note = ("Palisades opens on the earlier model: it learned from other neighbourhoods "
                "of this fire. The new model never saw Palisades and ranks its homes much "
                "worse here, though it does better on every other fire and on the Mountain "
                "test (see Results).")
    return {"ranking_labels": labels, "default_ranking": default, "ranking_note": note}


def _damage_codes(buildings: pd.DataFrame) -> np.ndarray:
    """0 no damage .. 4 destroyed, 9 not inspected (falls back to the destroyed flag)."""
    if "damage_code" in buildings:
        codes = buildings["damage_code"].fillna(NOT_INSPECTED).astype(int).to_numpy()
    else:
        codes = np.where(buildings["destroyed"].astype(int) == 1, 4, 0)
        if "damage" in buildings:
            text = buildings["damage"].astype(str)
            for code, prefix in ((1, "Affected"), (2, "Minor"), (3, "Major")):
                codes = np.where(text.str.startswith(prefix), code, codes)
    return np.where(buildings["inspected"].to_numpy(), codes, NOT_INSPECTED)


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
            "multifire": _multifire_results(), "demo": (data_dir() / "DEMO").exists()}


def _multifire_results() -> dict | None:
    """Revision 4: leave-one-fire-out development summaries and the Mountain test."""
    reports = reports_dir()
    populations, selected = {}, None
    for population, name in MULTI_POPULATION.items():
        report = _read_json(reports / f"multifire_development_{name}.json")
        if not report:
            populations[population] = None
            continue
        chosen = report["selected_model"]
        selected = selected or chosen
        columns = ["distance", "R3_palisades", chosen]
        boot = report.get("bootstrap_vs_distance", {})
        summary = {c: {"label": MULTI_LABELS.get(c, c),
                       "auc": report["summary"][c]["mean_auc_over_fires"],
                       "recall10": report["summary"][c]["mean_recall10_over_fires"],
                       "ci95": boot.get(c, {}).get("ci95")} for c in columns}
        per_fire = []
        for key, entry in report["per_fire"].items():
            per_fire.append({"key": key, "name": entry["name"], "year": entry["year"],
                             "buildings": entry["buildings"],
                             "destroyed": entry["destroyed_buildings"],
                             "hours": entry["eligible_issues"],
                             "auc": {c: entry.get(c, {}).get("macro_roc_auc") for c in columns}})
        experiment = report.get("palisades_experiment", {})
        palisades = [{"key": c, "label": label,
                      "auc": experiment.get("metrics", {}).get(c, {}).get("macro_roc_auc"),
                      "recall10": experiment.get("metrics", {}).get(c, {})
                      .get("macro_recall_at_10pct")}
                     for c, label in experiment.get("columns", {}).items()]
        populations[population] = {
            "fires": len(report["fires"]), "summary": summary, "columns": columns,
            "vs_distance": boot.get(f"{chosen}_minus_distance"),
            "vs_earlier": report.get("bootstrap_vs_R3_palisades", {})
            .get(f"{chosen}_minus_R3_palisades"),
            "per_fire": per_fire, "palisades": palisades}
    test = _read_json(reports / "mountain_test.json")
    test_out = None
    if test:
        chosen = test["selected_model"]
        test_out = {"fire": test["fire"], "name": test.get("name", "Mountain"),
                    "primary": test.get("primary_result"), "populations": {}}
        for population, name in MULTI_POPULATION.items():
            entry = test.get("populations", {}).get(name)
            if not entry:
                continue
            metrics = entry["metrics"]
            test_out["populations"][population] = {
                "buildings": metrics.get("buildings"), "hours": metrics.get("eligible_issues"),
                "models": {c: {"label": MULTI_LABELS.get(c, c),
                               "auc": metrics.get(c, {}).get("macro_roc_auc"),
                               "recall10": metrics.get(c, {}).get("macro_recall_at_10pct")}
                           for c in ("distance", "R3_palisades", chosen) if c in metrics}}
    if not any(populations.values()) and not test_out:
        return None
    return {"selected": selected, "selected_label": MULTI_LABELS.get(selected or "", None),
            "populations": populations, "test": test_out}
