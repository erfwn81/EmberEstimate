"""Write a small, entirely made-up Palisades-like dataset in the Phase 4 file formats.

Used by the tests and for working on the app's design without the real data. Nothing in it
comes from DINS, satellites or any model; a ``DEMO`` marker file makes the app say so.

    PYTHONPATH=src python -m emberestimate.webapp.demo outputs/demo_app
    EMBER_ROOT=outputs/demo_app PYTHONPATH=src python scripts/run_app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

IGNITION = pd.Timestamp("2025-01-07T18:30:00Z")
ORIGIN = np.array([357_800.0, 3_773_200.0])  # fake ignition point (UTM 11N)
WIND = np.array([-0.8, -0.6])  # spread direction (towards the south-west)


def _arrival_hours(xy: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    offset = xy - ORIGIN
    along = offset @ WIND
    across = np.abs(offset @ np.array([-WIND[1], WIND[0]]))
    hours = np.where(along > 0, along / 420 + across / 260, 30 + np.abs(along) / 150)
    return hours + rng.gamma(2.0, 0.8, len(xy))


def write_demo(root: Path, n_inspected: int = 2400, n_uninspected: int = 2600,
               seed: int = 7, park: bool = True) -> Path:
    from sklearn.metrics import roc_auc_score

    rng = np.random.default_rng(seed)
    data, reports = root / "data/active_fire", root / "reports/active_fire"
    data.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    (data / "DEMO").write_text("Made-up demo data for app development.\n")

    n = n_inspected + n_uninspected
    xy = np.c_[rng.uniform(349_000, 360_500, n), rng.uniform(3_766_500, 3_775_500, n)]
    arrival = _arrival_hours(xy, rng)
    inspected = np.arange(n) < n_inspected
    p_destroyed = 1 / (1 + np.exp(0.35 * (arrival - 9)))
    destroyed = (rng.random(n) < p_destroyed) & inspected & (arrival < 36)
    buildings = pd.DataFrame({"record_id": np.where(inspected, 100_000 + np.arange(n),
                                                    10_000_000 + np.arange(n)),
                              "x": xy[:, 0], "y": xy[:, 1],
                              "destroyed": destroyed.astype(int), "inspected": inspected})
    buildings["block"] = [f"{int(x // 937.5)}_{int(y // 937.5)}" for x, y in xy]
    other = rng.choice(["No Damage", "Affected (1-9%)", "Minor (10-25%)", "Major (26-50%)"], n,
                       p=[0.8, 0.14, 0.04, 0.02])
    buildings["damage"] = np.where(destroyed, "Destroyed (>50%)", np.where(inspected, other, None))
    buildings["structure_type"] = "Single Family Residence"
    static = _static_features(n, rng)
    for column, values in static.items():
        buildings[column] = values
    issues = [IGNITION.ceil("h") + pd.Timedelta(hours=h) for h in range(37)]

    rows, scores = [], []
    for issue in issues:
        hours = (issue - IGNITION).total_seconds() / 3600
        reached = arrival <= hours
        d_known = np.maximum(0, (arrival - hours) * 380 + rng.normal(0, 120, n))
        rows.append(pd.DataFrame({"record_id": buildings["record_id"], "issue": issue,
                                  "reached": reached, "d_known_m": d_known}))
        risk = ~reached
        noise = rng.normal(0, 1.0, risk.sum())
        part = pd.DataFrame({
            "record_id": buildings["record_id"][risk].to_numpy(), "issue": issue,
            "destroyed": buildings["destroyed"][risk].to_numpy(),
            "block": buildings["block"][risk].to_numpy(),
            "SD_hgb": 1 / (1 + np.exp(0.25 * (arrival[risk] - hours - 6) + noise)),
            # The made-up "new model" sees the same signal with less noise.
            "R4_lgbm": 1 / (1 + np.exp(0.25 * (arrival[risk] - hours - 6) + 0.6 * noise)),
            "S_hgb": rng.random(risk.sum()) * 0.6 + 0.2 * destroyed[risk],
            "distance_rank": -d_known[risk]})
        k = int(risk.sum())
        part["log_d_known"] = np.log1p(d_known[risk])
        part["log_d_recent"] = np.log1p(d_known[risk] * rng.uniform(1.0, 1.6, k))
        part["approach_m_per_h"] = rng.normal(300, 250, k)
        part["downwind_cos"] = rng.uniform(-1, 1, k)
        part["log_ember"] = rng.normal(2, 1, k)
        part["wind_speed_front"] = rng.normal(12, 3, k).round(1)
        part["gust_building"] = rng.normal(20, 5, k).round(1)
        part["hours_since_ignition"] = hours
        part["has_viirs"] = float(hours > 12)
        for column in static:
            part[column] = buildings[column][risk].to_numpy()
        for column, values in _r4_features(k, rng).items():
            part[column] = values
        scores.append(part)
    rows, scores = pd.concat(rows, ignore_index=True), pd.concat(scores, ignore_index=True)

    for suffix, keep in (("", inspected), ("_regional", np.ones(n, bool))):
        ids = set(buildings["record_id"][keep])
        buildings[keep].to_parquet(data / f"buildings{suffix}_palisades.parquet")
        rows[rows["record_id"].isin(ids)].to_parquet(
            data / f"forecast_rows{suffix}_palisades.parquet")
        part = scores[scores["record_id"].isin(ids)]
        base = [c for c in part.columns if c not in R4_DEMO_COLUMNS]
        part[base].to_parquet(data / f"oof{suffix}_palisades.parquet")
        (reports / f"stage3_palisades{suffix}.json").write_text(
            json.dumps(_report(part, roc_auc_score), indent=2))
        r4_keep = ["record_id", "issue", "block", "destroyed", "SD_hgb", "S_hgb",
                   "distance_rank", "R4_lgbm", *R4_DEMO_FEATURES]
        part[r4_keep].to_parquet(data / f"oof_r4{suffix}_palisades.parquet")
        population = "dins" if suffix == "" else "regional"
        r4 = _r4_report(part, roc_auc_score)
        (reports / f"r4_{population}.json").write_text(json.dumps(r4, indent=2))
        (reports / f"r4_{population}_secondary.json").write_text(
            json.dumps(_r4_secondary(r4), indent=2))

    _detections(arrival, xy, rng).to_pickle(data / "detections_palisades.pkl")
    if park:
        _write_park(data, reports, rng, roc_auc_score)
    return root


PARK_IGNITION = pd.Timestamp("2024-07-24T21:52:43Z")
PARK_ORIGIN = np.array([93_000.0, 4_418_000.0])  # fake Park-like ignition point (UTM 11N)


def _write_park(data: Path, reports: Path, rng: np.random.Generator, roc_auc_score,
                n_inspected: int = 1100, n_uninspected: int = 1500):
    """A made-up third fire in the revision-5 file formats (test_r5_*.parquet, park_test.json)."""
    n = n_inspected + n_uninspected
    xy = np.c_[rng.uniform(80_000, 108_000, n), rng.uniform(4_416_000, 4_448_000, n)]
    offset = xy - PARK_ORIGIN
    arrival = offset[:, 1] / 1400 + np.abs(offset[:, 0]) / 2200 + rng.gamma(2.0, 1.0, n)
    inspected = np.arange(n) < n_inspected
    destroyed = (rng.random(n) < 1 / (1 + np.exp(0.2 * (arrival - 14)))) & inspected
    buildings = pd.DataFrame({"record_id": np.where(inspected, 200_000 + np.arange(n),
                                                    20_000_000 + np.arange(n)),
                              "x": xy[:, 0], "y": xy[:, 1], "destroyed": destroyed.astype(int),
                              "inspected": inspected})
    buildings["block"] = [f"{int(x // 937.5)}_{int(y // 937.5)}" for x, y in xy]
    buildings["damage"] = np.where(destroyed, "Destroyed (>50%)",
                                   np.where(inspected, "No Damage", None))
    issues = [PARK_IGNITION.ceil("h") + pd.Timedelta(hours=h) for h in range(37)]
    rows, scores = [], []
    for issue in issues:
        hours = (issue - PARK_IGNITION).total_seconds() / 3600
        reached = arrival <= hours
        d_known = np.maximum(0, (arrival - hours) * 900 + rng.normal(0, 300, n))
        rows.append(pd.DataFrame({"record_id": buildings["record_id"], "issue": issue,
                                  "reached": reached, "d_known_m": d_known}))
        risk = ~reached
        k = int(risk.sum())
        signal = 0.18 * (arrival[risk] - hours - 8)
        noise = rng.normal(0, 1.4, k)
        scores.append(pd.DataFrame({
            "record_id": buildings["record_id"][risk].to_numpy(), "issue": issue,
            "block": buildings["block"][risk].to_numpy(),
            "destroyed": buildings["destroyed"][risk].to_numpy(),
            "inspected": inspected[risk], "d_known_m": d_known[risk],
            "hours_to_arrival": arrival[risk] - hours,
            "SD_hgb": 1 / (1 + np.exp(signal + noise)),
            "R5_lgbm": 1 / (1 + np.exp(signal + 0.8 * noise)),
            "S_hgb": rng.random(k), "distance_rank": -d_known[risk],
            "SD_hgb_noFP": 1 / (1 + np.exp(signal + 1.1 * noise)),
            "R5_lgbm_noFP": 1 / (1 + np.exp(signal + 0.9 * noise))}))
    rows, scores = pd.concat(rows, ignore_index=True), pd.concat(scores, ignore_index=True)
    columns = ("R5_lgbm", "SD_hgb", "S_hgb", "distance_rank", "R5_lgbm_noFP", "SD_hgb_noFP")
    report = {"fire": "park", "role": "test (DEMO DATA)", "protocol": "revision 5 (DEMO DATA)",
              "scored_at_utc": "2026-12-10T00:00:00+00:00", "populations": {}}
    for suffix, keep in (("", inspected), ("_regional", np.ones(n, bool))):
        ids = set(buildings["record_id"][keep])
        buildings[keep].to_parquet(data / f"buildings{suffix}_park.parquet")
        rows[rows["record_id"].isin(ids)].to_parquet(data / f"forecast_rows{suffix}_park.parquet")
        part = scores[scores["record_id"].isin(ids)]
        part.to_parquet(data / f"test_r5{suffix}_park.parquet")
        section = _report(part, roc_auc_score, columns)
        models = section["models"]

        def gap(plus, minus, models=models):
            value = models[plus]["macro_roc_auc"] - models[minus]["macro_roc_auc"]
            return {"difference": value, "ci95": [value - 0.03, value + 0.03],
                    "share_above_zero": 0.9, "supported": value - 0.03 > 0}

        section |= {"evaluable": True, "issues_scored": 37,
                    "primary_like": gap("R5_lgbm", "SD_hgb"),
                    "vs_distance": gap("R5_lgbm", "distance_rank"),
                    "footprint_free": gap("R5_lgbm_noFP", "SD_hgb_noFP"),
                    "imputed_footprint_area_share": 0.7}
        report["populations"]["dins" if suffix == "" else "regional"] = section
    report["primary_result"] = report["populations"]["dins"]["primary_like"]
    (reports / "park_test.json").write_text(json.dumps(report, indent=2))
    detections = _detections(arrival, xy, rng)
    shift = PARK_IGNITION - IGNITION
    detections["observed"] += shift
    detections["available"] += shift
    detections.to_pickle(data / "detections_park.pkl")


def _static_features(n: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    return {"footprint_area_m2": rng.lognormal(5.4, 0.5, n).round(1),
            "nn_building_dist_m": rng.gamma(3, 5, n).round(1),
            "bld_count_r30": rng.poisson(3, n), "bld_count_r100": rng.poisson(25, n),
            "bld_count_r300": rng.poisson(180, n), "elevation_m": rng.normal(150, 80, n).round(1),
            "slope_deg": rng.gamma(2, 5, n).round(1), "slope_r100_deg": rng.gamma(2, 5, n).round(1),
            "tpi300_m": rng.normal(0, 15, n).round(1), "northness": rng.uniform(-1, 1, n).round(2),
            "eastness": rng.uniform(-1, 1, n).round(2),
            "dist_wildland_m": rng.gamma(2, 120, n).round(0),
            "fuel_wildland_r0_30": rng.beta(1, 6, n).round(2),
            "fuel_wildland_r30_100": rng.beta(1, 4, n).round(2),
            "fuel_wildland_r100_300": rng.beta(1, 3, n).round(2)}


R4_DEMO_FEATURES = ["ndvi_r0_30", "ndvi_r30_100", "veg_r0_30", "veg_r30_100", "reached_r100",
                    "reached_share_r300", "log_d_reached", "newly_reached_r500",
                    "log_fire_points", "upwind_points_3km", "along_wind_m", "cross_wind_m"]
R4_DEMO_COLUMNS = {"R4_lgbm", *R4_DEMO_FEATURES}


def _r4_features(k: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    return {"ndvi_r0_30": rng.normal(0.12, 0.08, k), "ndvi_r30_100": rng.normal(0.13, 0.07, k),
            "veg_r0_30": rng.beta(2, 10, k), "veg_r30_100": rng.beta(2, 9, k),
            "reached_r100": rng.poisson(2, k).astype(float),
            "reached_share_r300": rng.beta(1, 3, k),
            "log_d_reached": rng.normal(6, 1, k), "newly_reached_r500": rng.poisson(5, k) * 1.0,
            "log_fire_points": rng.normal(4, 1, k), "upwind_points_3km": rng.poisson(8, k) * 1.0,
            "along_wind_m": rng.normal(0, 800, k), "cross_wind_m": rng.gamma(2, 400, k)}


def _r4_report(scores: pd.DataFrame, roc_auc_score) -> dict:
    """A revision-4-shaped report for the demo (made-up numbers, same keys as stage_r4.py)."""
    columns = ("R4_lgbm", "SD_hgb", "S_hgb", "distance_rank")
    report = _report(scores, roc_auc_score, columns)
    models = report["models"]
    gap = models["R4_lgbm"]["macro_roc_auc"] - models["SD_hgb"]["macro_roc_auc"]
    for name, shift in (("R4_hgb", 0.006), ("R4_hgb_noF1", 0.004), ("R4_hgb_noF2", 0.001),
                        ("R4_hgb_noF3", 0.005)):
        models[name] = dict(models["SD_hgb"], macro_roc_auc=models["SD_hgb"]["macro_roc_auc"]
                            + shift)
    report["bootstrap"] = {"roc_auc_vs_SD_hgb": {
        "R4_lgbm_minus_SD_hgb": {"ci95": [gap - 0.02, gap + 0.02], "share_above_zero": 0.97},
        "R4_hgb_minus_SD_hgb": {"ci95": [-0.01, 0.02], "share_above_zero": 0.7}}}
    report["tuned_per_fold"] = [
        {"fold": k, "inner_score": 0.65 + 0.01 * k,
         "params": {"num_leaves": 31, "learning_rate": 0.03, "n_estimators": 400,
                    "min_child_samples": 100, "subsample": 0.8, "colsample_bytree": 0.8,
                    "reg_lambda": 2.0}} for k in range(1, 6)]
    report["evaluation"] = "DEMO DATA"
    return {"development": report}


def _r4_secondary(report: dict) -> dict:
    """The r4_secondary.py output for the demo: new model minus the distance ranking."""
    models = report["development"]["models"]
    gap = models["R4_lgbm"]["macro_roc_auc"] - models["distance_rank"]["macro_roc_auc"]
    entry = {"difference": gap, "ci95": [gap - 0.05, gap + 0.05], "share_above_zero": 0.99}
    return {"comparison": "DEMO DATA", "development": {"roc_auc": entry}}


def _report(scores: pd.DataFrame, roc_auc_score,
            columns: tuple[str, ...] = ("SD_hgb", "S_hgb", "distance_rank")) -> dict:
    models, eligible = {}, []
    for issue, part in scores.groupby("issue"):
        if part["destroyed"].sum() >= 50 and (1 - part["destroyed"]).sum() >= 50:
            eligible.append(issue)
    for column in columns:
        per_issue = []
        for issue in eligible:
            part = scores[scores["issue"] == issue]
            top = part[column] >= part[column].quantile(0.9)
            per_issue.append({"issue": str(issue),
                              "roc_auc": float(roc_auc_score(part["destroyed"], part[column])),
                              "recall_at_10pct": float(part.loc[top, "destroyed"].sum()
                                                       / max(1, part["destroyed"].sum()))})
        models[column] = {
            "macro_roc_auc": float(np.mean([r["roc_auc"] for r in per_issue])),
            "macro_recall_at_10pct": float(np.mean([r["recall_at_10pct"] for r in per_issue])),
            "per_issue": per_issue}
    return {"fire": "palisades", "role": "development (DEMO DATA)",
            "eligible_issues": [str(i) for i in eligible],
            "buildings": int(scores["record_id"].nunique()), "models": models}


def _detections(arrival: np.ndarray, xy: np.ndarray, rng: np.random.Generator) -> pd.DataFrame:
    """GOES-like 2 km pixels every 30 minutes and a few VIIRS-like points per overpass."""
    cell = 2_000.0
    rows = []
    for step in range(0, 37 * 2):
        hours = step / 2
        burning = xy[(arrival <= hours) & (arrival > hours - 3)]
        if len(burning) == 0:
            continue
        observed = IGNITION + pd.Timedelta(hours=hours)
        for cx, cy in {(float(x // cell * cell), float(y // cell * cell)) for x, y in burning}:
            ring = [(cx, cy), (cx + cell, cy), (cx + cell, cy + cell), (cx, cy + cell), (cx, cy)]
            rows.append({"source": "goes18", "observed": observed,
                         "available": observed + pd.Timedelta(minutes=2),
                         "x": cx + cell / 2, "y": cy + cell / 2, "footprint": ring})
        if step % 12 == 6:
            pick = burning[rng.choice(len(burning), min(40, len(burning)), replace=False)]
            for x, y in pick:
                rows.append({"source": "viirs_n20", "observed": observed,
                             "available": observed + pd.Timedelta(minutes=45),
                             "x": float(x), "y": float(y), "footprint": None})
    frame = pd.DataFrame(rows)
    frame["observed"] = pd.to_datetime(frame["observed"], utc=True)
    frame["available"] = pd.to_datetime(frame["available"], utc=True)
    return frame


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs/demo_app")
    print("demo data written to", write_demo(target))
