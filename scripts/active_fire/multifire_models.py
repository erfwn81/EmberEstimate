"""Revision 4 development: leave-one-fire-out over the development fires.

For one population (regional = primary, inspected = secondary) this script
* scores every development fire with models fitted on the other development fires
  (R3_pooled, V4_logistic, V4_hgb, V4_ensemble), with the Palisades-only revision 3 model
  (R3_palisades; Palisades itself by block cross-validation) and with distance;
* reports per-fire macro AUC over eligible issues and the mean over fires with a
  fire-stratified block bootstrap, and applies the selection rule (regional population);
* runs the Palisades experiment: block cross-validation inside Palisades with and without the
  other fires added to every training fold.

Writes reports/active_fire/multifire_development_<population>.json and
data/active_fire/multi/<fire>/scores_<population>.parquet (git-ignored). Mountain is never
read here.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from emberestimate.active_fire import pooled
from emberestimate.active_fire.fires import REGISTRY, fire_dir

REPORT = Path("reports/active_fire")


def block_cv(frame: pd.DataFrame, kinds, extra: pd.DataFrame | None = None,
             size: int | None = None) -> dict[str, np.ndarray]:
    """Out-of-fold scores inside one fire; ``extra`` (other fires) joins every training fold.

    Every training-fold row of the fire is used (as revision 3 did), with or without ``extra``,
    so the two arms of the Palisades experiment differ only by the added fires (D042).
    """
    out = {k: np.zeros(len(frame)) for k in kinds}
    for train_index, test_index in GroupKFold(5).split(frame, groups=frame["block"]):
        train = frame.iloc[train_index]
        train = train.assign(weight=np.sqrt(size or len(frame)) / len(train))
        if extra is not None:
            train = pd.concat([train, extra], ignore_index=True)
        scores = pooled.score_all(train, frame.iloc[test_index], kinds)
        for kind in kinds:
            out[kind][test_index] = scores[kind]
        if "V4_ensemble" in out and "V4_ensemble" in scores:
            out["V4_ensemble"][test_index] = scores["V4_ensemble"]
    return out


def summary(per_fire: dict, columns) -> dict:
    out = {}
    for column in columns:
        values = [m[column]["macro_roc_auc"] for m in per_fire.values() if column in m]
        recall = [m[column]["macro_recall_at_10pct"] for m in per_fire.values() if column in m]
        out[column] = {"mean_auc_over_fires": float(np.mean(values)) if values else None,
                       "mean_recall10_over_fires": float(np.mean(recall)) if recall else None,
                       "fires": len(values)}
    return out


def main(population: str, reps: int, selected: str | None):
    started = time.time()
    usable = pooled.usable_fires()
    frames = {f: pooled.load_rows(f, population) for f in usable}
    # A fire whose homes were all inside the detected fire area at the first forecast has no
    # at-risk rows: nothing to score and nothing to train on (D043).
    no_rows = [f for f in usable if frames[f].empty]
    fires = [f for f in usable if f not in no_rows]
    for fire in no_rows:
        del frames[fire]
    print(population, "fires:", fires, "| no at-risk rows:", no_rows, flush=True)
    sizes = {f: len(frame) for f, frame in frames.items()}
    samples = {f: pooled.sample(frame) for f, frame in frames.items()}

    palisades_model = pooled.fit("R3_palisades", frames["palisades"].assign(weight=1.0))
    for fire in fires:
        train = pooled.pool({f: samples[f] for f in fires if f != fire}, sizes)
        scores = pooled.score_all(train, frames[fire], ["R3_pooled", "V4_logistic", "V4_hgb"])
        for kind, values in scores.items():
            frames[fire][kind] = values
        if fire != "palisades":
            frames[fire]["R3_palisades"] = palisades_model.predict(frames[fire])
        print(f"  {fire:12s} scored ({time.time() - started:.0f} s)", flush=True)
    frames["palisades"]["R3_palisades"] = block_cv(frames["palisades"],
                                                   ["R3_palisades"])["R3_palisades"]

    per_fire = {f: pooled.fire_metrics(frames[f], pooled.SCORES) for f in fires}
    means = summary(per_fire, pooled.SCORES)
    if selected is None:
        selected = max(pooled.CANDIDATES, key=lambda c: means[c]["mean_auc_over_fires"] or -1)
    boot_distance = pooled.stratified_bootstrap(frames, pooled.SCORES, reps, seed=0,
                                                base="distance")
    boot_r3 = pooled.stratified_bootstrap(frames, ["R3_palisades", selected], reps, seed=1,
                                          base="R3_palisades")

    # Palisades: does adding the other fires help inside Palisades?
    kinds = ["V4_logistic", "V4_hgb"] if selected == "V4_ensemble" else [selected]
    others = pooled.pool({f: samples[f] for f in fires if f != "palisades"}, sizes)
    palisades = frames["palisades"]
    alone = block_cv(palisades, kinds)
    plus = block_cv(palisades, kinds, extra=others, size=sizes["palisades"])
    if selected == "V4_ensemble":
        alone["V4_ensemble"] = (alone["V4_logistic"] + alone["V4_hgb"]) / 2
        plus["V4_ensemble"] = (plus["V4_logistic"] + plus["V4_hgb"]) / 2
    palisades = palisades.assign(palisades_only_new=alone[selected],
                                 palisades_plus_fires=plus[selected])
    frames["palisades"] = palisades
    experiment_columns = ["distance", "R3_palisades", "palisades_only_new", selected,
                          "palisades_plus_fires"]
    experiment = pooled.fire_metrics(palisades, experiment_columns)
    experiment_boot = pooled.stratified_bootstrap({"palisades": palisades}, experiment_columns,
                                                  reps, seed=2, base="R3_palisades")

    for fire, frame in frames.items():
        keep = ["record_id", "issue", *[c for c in pooled.SCORES if c in frame],
                *[c for c in ("palisades_only_new", "palisades_plus_fires") if c in frame]]
        frame[keep].to_parquet(fire_dir(fire) / f"scores_{population}.parquet")

    report = {
        "protocol": "revision 4", "population": population,
        "evaluation": "leave-one-fire-out over development fires; per fire, mean ROC-AUC "
                      f"over issues with >= {pooled.MIN_ISSUE} destroyed and not destroyed",
        "usable_fires": usable, "fires_without_at_risk_rows": no_rows,
        "fires": fires, "selected_model": selected,
        "selection_rule": "highest mean AUC over fires among V4 candidates (regional)",
        "labels": pooled.LABELS, "summary": means,
        "bootstrap_vs_distance": boot_distance, "bootstrap_vs_R3_palisades": boot_r3,
        "per_fire": {f: {"name": REGISTRY[f].name, "year": REGISTRY[f].year} | m
                     for f, m in per_fire.items()},
        "palisades_experiment": {
            "model": selected,
            "columns": {"distance": "Distance to the fire only",
                        "R3_palisades": "Earlier model, trained on Palisades only "
                                        "(block cross-validation)",
                        "palisades_only_new": "New model, trained on Palisades only "
                                              "(block cross-validation)",
                        selected: "New model, trained on the other fires only "
                                  "(never saw Palisades)",
                        "palisades_plus_fires": "New model, trained on Palisades and the other "
                                                "fires (block cross-validation)"},
            "metrics": experiment, "bootstrap_vs_R3_palisades": experiment_boot},
        "runtime_seconds": round(time.time() - started)}
    REPORT.mkdir(parents=True, exist_ok=True)
    path = REPORT / f"multifire_development_{population}.json"
    path.write_text(json.dumps(report, indent=1, default=str) + "\n")
    print(json.dumps({c: means[c] for c in pooled.SCORES}, indent=1))
    print("selected:", selected)
    print("palisades experiment:", {c: experiment.get(c, {}).get("macro_roc_auc")
                                    for c in experiment_columns})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--population", choices=["regional", "inspected"], default="regional")
    parser.add_argument("--reps", type=int, default=500)
    parser.add_argument("--selected", choices=pooled.CANDIDATES, default=None,
                        help="use the model selected on the regional population")
    arguments = parser.parse_args()
    main(arguments.population, arguments.reps, arguments.selected)
