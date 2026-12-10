"""Exploratory, after the Camp test (protocol revision 7): where in time the rankings differ.

Reads the locked test outputs (``data/active_fire/multi/camp/scores_v7_<population>.parquet``
and ``reports/active_fire/camp_test.json``, which must exist) and writes
``reports/active_fire/camp_exploratory.json``: for every eligible issue time the homes still
ahead of the fire, how many were destroyed and each ranking's ROC-AUC; and, at the first issue
times, the ROC-AUC of every model input on its own and the inputs the pooled models follow
most closely (Spearman correlation). Nothing here changes the registered result.

Usage: PYTHONPATH=src python scripts/active_fire/camp_exploratory.py [--population regional]
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from emberestimate.active_fire import v7
from emberestimate.active_fire.fires import fire_dir

FIRE = "camp"
TEST = Path("reports/active_fire/camp_test.json")
OUT = Path("reports/active_fire/camp_exploratory.json")
RANKINGS = ["V7_ensemble", "V4_ensemble", "distance", "R3_palisades"]
FIRST = 3  # issue times examined input by input
MIN_CLASS = 10


def _auc(y, x) -> float | None:
    x = pd.Series(x, dtype=float)
    ok = x.notna().to_numpy()
    if x[ok].nunique() < 2 or len(set(y[ok])) < 2:
        return None
    return float(roc_auc_score(y[ok], x[ok]))


def main(population: str):
    if not TEST.exists():
        raise SystemExit("camp_test.json is missing: the exploratory step runs after the test.")
    directory = fire_dir(FIRE)
    scores = pd.read_parquet(directory / f"scores_v7_{population}.parquet")
    buildings = pd.read_parquet(directory / "buildings.parquet")
    features = v7.FEATURES["V4"]
    rows = pd.read_parquet(directory / "rows.parquet")
    static = [c for c in features if c in buildings.columns and c not in rows.columns]
    frame = (scores.merge(rows, on=["record_id", "issue"], how="left")
             .merge(buildings[["record_id", "destroyed", *static]], on="record_id", how="left"))

    hours, first = [], {}
    for issue, group in frame.groupby("issue", sort=True):
        y = group["destroyed"].to_numpy()
        destroyed = int(y.sum())
        if destroyed < MIN_CLASS or len(y) - destroyed < MIN_CLASS:
            continue
        local = pd.Timestamp(issue).tz_convert("America/Los_Angeles")
        hours.append({"issue_utc": pd.Timestamp(issue).isoformat(),
                      "local": local.strftime("%Y-%m-%d %H:%M"), "at_risk": int(len(y)),
                      "destroyed": destroyed,
                      "auc": {c: _auc(y, group[c]) for c in RANKINGS}})
        if len(first) < FIRST:
            inputs = {c: _auc(y, group[c]) for c in features}
            follows = {}
            for model in ("V7_ensemble", "V4_ensemble"):
                rho = {c: float(group[model].corr(group[c].astype(float), method="spearman"))
                       for c in features if group[c].nunique() > 1}
                follows[model] = dict(sorted(rho.items(), key=lambda kv: -abs(kv[1]))[:8])
            first[local.strftime("%H:%M")] = {"inputs_auc": inputs, "models_follow": follows}

    destroyed = np.array([h["destroyed"] for h in hours], float)
    summary = {}
    for c in RANKINGS:
        auc = np.array([h["auc"][c] for h in hours], float)
        summary[c] = {"mean_over_hours": float(np.nanmean(auc)),
                      "weighted_by_destroyed": float(np.nansum(auc * destroyed)
                                                     / destroyed[np.isfinite(auc)].sum()),
                      "first_two_hours": float(np.nanmean(auc[:2]))}
    report = {"fire": FIRE, "population": population, "exploratory": True,
              "note": "after the locked test; does not change the registered result",
              "hours": hours, "summary": summary, "first_issues": first,
              "share_of_destroyed_ahead_in_first_two_hours": float(destroyed[:2].max()
                                                                   / destroyed.max())}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1) + "\n")
    for h in hours[:6]:
        print(h["local"], h["at_risk"], h["destroyed"],
              {k: None if v is None else round(v, 3) for k, v in h["auc"].items()})
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--population", choices=["regional", "inspected"], default="regional")
    main(parser.parse_args().population)
