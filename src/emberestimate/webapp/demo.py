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
               seed: int = 7) -> Path:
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
        scores.append(pd.DataFrame({
            "record_id": buildings["record_id"][risk].to_numpy(), "issue": issue,
            "destroyed": buildings["destroyed"][risk].to_numpy(),
            "SD_hgb": 1 / (1 + np.exp(0.25 * (arrival[risk] - hours - 6) + noise)),
            "S_hgb": rng.random(risk.sum()) * 0.6 + 0.2 * destroyed[risk],
            "distance_rank": -d_known[risk]}))
    rows, scores = pd.concat(rows, ignore_index=True), pd.concat(scores, ignore_index=True)

    for suffix, keep in (("", inspected), ("_regional", np.ones(n, bool))):
        ids = set(buildings["record_id"][keep])
        buildings[keep].to_parquet(data / f"buildings{suffix}_palisades.parquet")
        rows[rows["record_id"].isin(ids)].to_parquet(
            data / f"forecast_rows{suffix}_palisades.parquet")
        part = scores[scores["record_id"].isin(ids)]
        part.to_parquet(data / f"oof{suffix}_palisades.parquet")
        (reports / f"stage3_palisades{suffix}.json").write_text(
            json.dumps(_report(part, roc_auc_score), indent=2))

    _detections(arrival, xy, rng).to_pickle(data / "detections_palisades.pkl")
    return root


def _report(scores: pd.DataFrame, roc_auc_score) -> dict:
    models, eligible = {}, []
    for issue, part in scores.groupby("issue"):
        if part["destroyed"].sum() >= 50 and (1 - part["destroyed"]).sum() >= 50:
            eligible.append(issue)
    for column in ("SD_hgb", "S_hgb", "distance_rank"):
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
