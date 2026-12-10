"""Revision 7 development: leave-one-fire-out over the eleven development fires.

For one population (regional = primary, inspected = secondary) every development fire (the
revision 4 development fires with at-risk rows plus Mountain) is scored by models fitted on
the other development fires:

* the revision 7 model fixed at registration (emberestimate.active_fire.v7: V7_logistic,
  V7_hgb and their average V7_ensemble; class-balanced, equal fire weights);
* the revision 4 final model V4_ensemble (revision 4 weights), refitted the same way;
* the Palisades-only revision 3 model (R3_palisades; on Palisades the revision 4 block
  out-of-fold scores) and distance.

Reports per-fire metrics, the mean over fires and fire-stratified block bootstraps (V7 vs
V4_ensemble and vs distance). Writes reports/active_fire/v7_development_<population>.json and
data/active_fire/multi/<fire>/scores_v7_<population>.parquet (git-ignored). Camp is never read.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import pooled, v7
from emberestimate.active_fire.fires import REGISTRY, fire_dir

REPORT = Path("reports/active_fire")
COLUMNS = ["distance", "R3_palisades", "V4_ensemble", *v7.MEMBERS, v7.FINAL]
EXTRA = ["destruction_weighted_auc", "early_auc", "arrival_recall", "arrival_precision"]


def summary(per_fire: dict) -> dict:
    out = {}
    for column in COLUMNS:
        rows = [m[column] for m in per_fire.values() if column in m]
        item = {"mean_auc_over_fires": float(np.mean([r["macro_roc_auc"] for r in rows])),
                "mean_recall10_over_fires": float(np.mean([r["macro_recall_at_10pct"]
                                                           for r in rows])),
                "fires": len(rows)}
        for key in EXTRA:
            values = [r[key] for r in rows if r.get(key) is not None]
            item[f"mean_{key}"] = float(np.mean(values)) if values else None
        out[column] = item
    return out


def palisades_out_of_fold(frame: pd.DataFrame, population: str) -> np.ndarray:
    """R3_palisades on Palisades: the revision 4 block out-of-fold scores, row by row."""
    oof = pd.read_parquet(fire_dir("palisades") / f"scores_{population}.parquet",
                          columns=["record_id", "issue", "R3_palisades"])
    oof["issue"] = pd.to_datetime(oof["issue"], utc=True)
    merged = frame[["record_id", "issue"]].merge(oof, on=["record_id", "issue"], how="left",
                                                 validate="one_to_one")
    if merged["R3_palisades"].isna().any():
        raise SystemExit("Palisades out-of-fold scores do not cover every row")
    return merged["R3_palisades"].to_numpy()


def main(population: str, reps: int):
    started = time.time()
    frames = {}
    for fire in v7.development_fires():
        frame = pooled.load_rows(fire, population)
        if len(frame):
            frames[fire] = v7.add_relative(frame)
    fires = list(frames)
    print(population, "fires:", fires, flush=True)
    pool = v7.Pool(frames)
    palisades_model = pooled.fit("R3_palisades", frames["palisades"].assign(weight=1.0))
    for fire in fires:
        others = [f for f in fires if f != fire]
        frame = frames[fire]
        old = pool.rows(others, "rev4")
        frame["V4_ensemble"] = pooled.score_all(old, frame,
                                                ["V4_logistic", "V4_hgb"])["V4_ensemble"]
        del old
        new = pool.rows(others, v7.SCHEME)
        for name, values in v7.score_final(new, frame).items():
            frame[name] = values
        del new
        frame["R3_palisades"] = (palisades_out_of_fold(frame, population)
                                 if fire == "palisades" else palisades_model.predict(frame))
        print(f"  {fire:10s} scored ({time.time() - started:.0f} s)", flush=True)

    per_fire = {}
    for fire in fires:
        metrics = pooled.fire_metrics(frames[fire], COLUMNS)
        for column in COLUMNS:
            if column in metrics:
                metrics[column].update(v7.extra_metrics(frames[fire], column))
        per_fire[fire] = metrics
    means = summary(per_fire)
    boot_v4 = pooled.stratified_bootstrap(frames, ["V4_ensemble", v7.FINAL], reps, seed=0,
                                          base="V4_ensemble")
    boot_distance = pooled.stratified_bootstrap(frames, ["distance", v7.FINAL, "V4_ensemble"],
                                                reps, seed=1, base="distance")
    for fire, frame in frames.items():
        frame[["record_id", "issue", *COLUMNS]].to_parquet(
            fire_dir(fire) / f"scores_v7_{population}.parquet")

    report = {
        "protocol": "revision 7", "population": population,
        "evaluation": "leave-one-fire-out over development fires; per fire, mean ROC-AUC "
                      f"over issues with >= {pooled.MIN_ISSUE} destroyed and not destroyed",
        "fires": fires, "destroyed_homes": pool.destroyed, "weights": v7.SCHEME,
        "final_model": v7.FINAL, "members": {k: list(v) for k, v in v7.MEMBERS.items()},
        "labels": v7.LABELS | {"V4_ensemble": pooled.LABELS["V4_ensemble"],
                               "R3_palisades": pooled.LABELS["R3_palisades"],
                               "distance": pooled.LABELS["distance"]},
        "summary": means, "bootstrap_vs_V4_ensemble": boot_v4,
        "bootstrap_vs_distance": boot_distance,
        "per_fire": {f: {"name": REGISTRY[f].name, "year": REGISTRY[f].year} | m
                     for f, m in per_fire.items()},
        "runtime_seconds": round(time.time() - started)}
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"v7_development_{population}.json").write_text(
        json.dumps(report, indent=1, default=str) + "\n")
    for column in COLUMNS:
        m = means[column]
        print(f"{column:13s} mean AUC {m['mean_auc_over_fires']:.3f}  weighted "
              f"{m['mean_destruction_weighted_auc']:.3f}  early {m['mean_early_auc']:.3f}  "
              f"arrival recall {m['mean_arrival_recall']:.0%}", flush=True)
    print("V7 minus V4:", boot_v4.get(f"{v7.FINAL}_minus_V4_ensemble"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--population", choices=["regional", "inspected"], default="regional")
    parser.add_argument("--reps", type=int, default=500)
    arguments = parser.parse_args()
    main(arguments.population, arguments.reps)
