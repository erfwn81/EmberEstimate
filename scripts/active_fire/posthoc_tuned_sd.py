"""Post hoc (not registered): is the revision-4 gain the new data or the tuned learner?

Revision 4 found that the tuned LightGBM on SD + F1 + F2 + F3 (R4_lgbm) ranks Palisades homes
better than the revision-3 HGB on SD (SD_hgb), while the revision-3 HGB given the new features
(R4_hgb) gains little. The protocol had no tuned model *without* the new features, so the split
between "new data" and "tuned learner" was only indicative. This script adds that model:

    SD_lgbm   the same tuner (inner GroupKFold(3) over blocks, 25 TPE trials, seed 0, same
              search space and objective) on the 24 SD features only, out-of-fold on Palisades
              with the revision-3/4 outer folds.

It reports SD_lgbm - SD_hgb (learner effect) and R4_lgbm - SD_lgbm (data effect given the tuned
learner) with the registered block bootstrap (1,000 resamples, seed 4 for AUC, seed 5 for
Recall@10%). It reads only Palisades rows and the saved revision-4 out-of-fold scores, writes
reports/active_fire/posthoc_tuned_sd_<population>.json and checkpoints each fold under
data/active_fire/posthoc_checkpoints. Every number it prints is exploratory.

    PYTHONPATH=src .venv/bin/python scripts/active_fire/posthoc_tuned_sd.py --population dins
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage_r4 import SD, column_summary, lgbm, load, tune  # noqa: E402

from emberestimate.active_fire.modeling import block_bootstrap, eligible_issues  # noqa: E402

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire")
CHECKPOINTS = DATA / "posthoc_checkpoints"
COLUMNS = ["SD_hgb", "SD_lgbm", "R4_hgb", "R4_lgbm", "distance_rank"]


def out_of_fold(frame: pd.DataFrame, population: str, trials: int) -> tuple[np.ndarray, list]:
    folds = list(GroupKFold(n_splits=5).split(frame, groups=frame["block"]))
    score, tuned = np.zeros(len(frame)), []
    CHECKPOINTS.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    for k, (train, test) in enumerate(folds):
        checkpoint = CHECKPOINTS / f"sd_lgbm_{population}_fold{k + 1}_trials{trials}.json"
        if checkpoint.exists():
            saved = json.loads(checkpoint.read_text())
            if saved["rows"] != len(test):
                raise SystemExit(f"{checkpoint} does not match this fold; delete it and rerun")
            best = {"params": saved["params"], "inner_score": saved["inner_score"]}
            score[test] = saved["scores"]
        else:
            part = frame.loc[train].reset_index(drop=True)
            best = tune(part, SD, trials)
            model = lgbm(best["params"]).fit(part[SD].to_numpy(np.float32), part["destroyed"])
            score[test] = model.predict_proba(frame.loc[test, SD].to_numpy(np.float32))[:, 1]
            checkpoint.write_text(json.dumps(best | {"rows": int(len(test)),
                                                     "scores": score[test].tolist()}))
        tuned.append({"fold": k + 1} | best)
        print(f"SD_lgbm fold {k + 1}: inner {best['inner_score']:.4f} "
              f"{time.monotonic() - started:.0f} s", flush=True)
    return score, tuned


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--population", choices=["dins", "regional"], default="dins")
    parser.add_argument("--trials", type=int, default=25)
    parser.add_argument("--reps", type=int, default=1000)
    arguments = parser.parse_args()
    suffix = "" if arguments.population == "dins" else f"_{arguments.population}"

    frame = load("palisades", arguments.population)
    saved = pd.read_parquet(DATA / f"oof_r4{suffix}_palisades.parquet",
                            columns=["record_id", "issue", "SD_hgb", "R4_hgb", "R4_lgbm",
                                     "distance_rank"])
    frame = frame.merge(saved, on=["record_id", "issue"], how="left", validate="one_to_one")
    if frame[["SD_hgb", "R4_lgbm"]].isna().any().any():
        raise SystemExit("revision-4 out-of-fold scores missing: run stage_r4.py first")
    frame["SD_lgbm"], tuned = out_of_fold(frame, arguments.population, arguments.trials)

    issues = eligible_issues(frame)
    probability = {"distance_rank": False}
    models = {c: column_summary(frame, c, issues, probability.get(c, True)) for c in COLUMNS}
    for summary in models.values():
        summary.pop("per_issue")
    comparisons = {"learner_effect": ["SD_hgb", "SD_lgbm"],
                   "data_effect_given_tuned_learner": ["SD_lgbm", "R4_lgbm"]}
    report = {"label": "post hoc, not registered (exploratory)", "fire": "palisades",
              "population": arguments.population, "eligible_issues": len(issues),
              "trials": arguments.trials, "reps": arguments.reps, "tuned_per_fold": tuned,
              "models": models, "comparisons": {}}
    for name, (reference, other) in comparisons.items():
        out = {}
        for key, seed in (("roc_auc", 4), ("recall_at_10pct", 5)):
            boot = block_bootstrap(frame, [reference, other], issues, reps=arguments.reps,
                                   seed=seed, key=key)[f"{other}_minus_{reference}"]
            point = models[other][f"macro_{key}"] - models[reference][f"macro_{key}"]
            out[key] = {"difference": point, "ci95": boot["ci95"],
                        "share_above_zero": boot["share_above_zero"],
                        "clearly_above_zero": boot["ci95"][0] > 0,
                        "clearly_below_zero": boot["ci95"][1] < 0}
        report["comparisons"][name] = {"minus": reference, "model": other} | out
        auc = out["roc_auc"]
        print(f"{other} - {reference}: {auc['difference']:+.4f} "
              f"CI {auc['ci95'][0]:+.4f} .. {auc['ci95'][1]:+.4f}", flush=True)
    for column in COLUMNS:
        print(f"  {column:14s} macro AUC {models[column]['macro_roc_auc']:.4f} "
              f"R@10 {models[column]['macro_recall_at_10pct']:.3f}", flush=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    path = REPORT / f"posthoc_tuned_sd_{arguments.population}.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
