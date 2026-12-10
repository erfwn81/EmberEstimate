"""Revision 8 pilot: exploratory, development fires only (12 fires, Camp included).

Leave-one-fire-out: every fire is scored by models fitted on the other 11. A variant is an
ensemble like revision 7's (mean probability of a logistic and a boosted-trees member) with
given training weights and features (emberestimate.active_fire.v8). Each variant is also
blended with distance (mean of the two within-issue percentiles; "+dist").

Selection rule, fixed before this pilot ran: the highest mean over fires of the
destruction-weighted AUC, among variants whose mean AUC over fires is within 0.01 of
revision 7's (W2_V7); the plain mean, the first-hours AUC and the four fires with more than
1,000 destroyed homes are reported beside it.

Saves scores to data/active_fire/multi/v8_pilot/<fire>_<population>.parquet and writes
reports/active_fire/v8_pilot_<population>.json (both git-ignored).
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import pooled, v7, v8
from emberestimate.active_fire.fires import MULTI

REPORT = Path("reports/active_fire")
OUT = MULTI / "v8_pilot"
WEIGHTS = {"W0": "rev4", "W2": "bal_equal", "WS": "bal_sqrt_destroyed", "WD": "bal_destroyed",
           "DE": "dw_equal", "DS": "dw_sqrt_destroyed", "DD": "dw_destroyed"}
# feature key -> members (learner, feature set, hgb settings, monotone set)
ENSEMBLES = {
    "V4": [("logistic", "V4", "base", "base"), ("hgb", "V4", "base", "base")],  # revision 4
    "V7": [("logistic", "V4", "base", "base"), ("hgb", "V7", "base", "rel")],   # revision 7
    "V7s": [("logistic", "V4s", "base", "base"), ("hgb", "V7s", "base", "rel")],  # no static
}
DEFAULT = ["W0_V4", "W2_V7", "WS_V7", "WD_V7", "DE_V7", "DS_V7", "DD_V7", "W2_V7s", "DS_V7s",
           "DD_V7s"]
BASELINE = "W2_V7"


def spec(name: str):
    prefix, features = name.split("_", 1)
    return WEIGHTS[prefix], ENSEMBLES[features]


def metrics_row(frame: pd.DataFrame, columns: list[str]) -> dict:
    base = pooled.fire_metrics(frame, columns)
    row = {"eligible_issues": base["eligible_issues"],
           "destroyed_buildings": base["destroyed_buildings"]}
    if base["eligible_issues"]:
        for column in columns:
            extra = v7.extra_metrics(frame, column)
            row[column] = {"auc": base[column]["macro_roc_auc"],
                           "weighted": extra["destruction_weighted_auc"],
                           "early": extra["early_auc"],
                           "arrival_recall": extra["arrival_recall"]}
    return row


def main(population: str, variants: list[str]):
    started = time.time()
    frames = {}
    for fire in v8.development_fires():
        frame = pooled.load_rows(fire, population)
        if len(frame):
            frames[fire] = v7.add_relative(frame)
    fires = list(frames)
    pool = v8.Pool(frames)
    print(population, "fires", fires, "destroyed homes", pool.destroyed, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for target in fires:
        others = [f for f in fires if f != target]
        frame = frames[target]
        for scheme in dict.fromkeys(spec(v)[0] for v in variants):
            train = pool.rows(others, scheme)
            for name in variants:
                weights, members = spec(name)
                if weights != scheme:
                    continue
                scores = [v7.fit(learner, v8.FEATURES[features], train, hgb, monotone)
                          .predict(frame) for learner, features, hgb, monotone in members]
                frame[name] = np.mean(scores, axis=0).astype("float32")
            del train
        distance_rank = v7.issue_rank(frame, "distance")
        blends = []
        for name in variants:
            frame[f"{name}+dist"] = ((v7.issue_rank(frame, name) + distance_rank) / 2
                                     ).astype("float32")
            blends.append(f"{name}+dist")
        columns = ["distance", *variants, *blends]
        frame[["record_id", "issue", "destroyed", *columns]].to_parquet(
            OUT / f"{target}_{population}.parquet")
        results[target] = metrics_row(frame, columns)
        print(f"{target} ({time.time() - started:.0f} s)", flush=True)
        frames[target] = frame.drop(columns=[*variants, *blends])

    summary = summarize(results, ["distance", *variants, *[f"{v}+dist" for v in variants]],
                        pool.destroyed)
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"v8_pilot_{population}.json").write_text(json.dumps({
        "status": "exploratory pilot before any revision 8 registration (development fires)",
        "population": population, "fires": fires, "destroyed_homes": pool.destroyed,
        "variants": variants, "baseline": BASELINE, "summary": summary, "results": results,
        "runtime_seconds": round(time.time() - started)}, indent=1, default=str) + "\n")


def summarize(results: dict, columns: list[str], destroyed: dict) -> dict:
    fires = [f for f in results if results[f]["eligible_issues"]]
    big = [f for f in fires if destroyed[f] > v8.BIG_FIRES]
    summary = {}
    for column in columns:
        values = {k: [results[f][column][k] for f in fires if results[f][column][k] is not None]
                  for k in ("auc", "weighted", "early", "arrival_recall")}
        summary[column] = {k: float(np.mean(v)) for k, v in values.items()}
        summary[column]["weighted_big"] = float(np.mean([results[f][column]["weighted"]
                                                         for f in big]))
        summary[column]["weighted_by_fire"] = {f: results[f][column]["weighted"] for f in fires}
    base = summary.get(BASELINE)
    print(f"\n{'variant':18s} {'AUC':>6s} {'weighted':>9s} {'big4 w':>7s} {'early':>6s} "
          f"{'arrival':>8s}  weighted by fire ({', '.join(f[:4] for f in fires)})")
    for column in columns:
        s = summary[column]
        flag = ""
        if base is not None and column != BASELINE and column != "distance":
            flag = " *" if s["auc"] >= base["auc"] - 0.01 else ""
        print(f"{column:18s} {s['auc']:6.3f} {s['weighted']:9.3f} {s['weighted_big']:7.3f} "
              f"{s['early']:6.3f} {s['arrival_recall']:8.1%}  "
              + " ".join(f"{s['weighted_by_fire'][f]:.2f}" for f in fires) + flag)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--population", choices=["regional", "inspected"], default="regional")
    parser.add_argument("--variants", nargs="*", default=DEFAULT)
    arguments = parser.parse_args()
    main(arguments.population, arguments.variants)
