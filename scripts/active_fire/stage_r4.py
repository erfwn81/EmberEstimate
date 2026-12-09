"""Protocol revision 4: stronger models on Palisades (out-of-fold), then exploratory transfer.

Registered 2026-12-09 (docs/PREREGISTERED_EVALUATION_PROTOCOL.md, revision 4) before any
revision-4 feature or model existed.

  development   Palisades, GroupKFold(5) over 937.5 m blocks (the revision-3 folds)
    SD_hgb          revision-3 model, recomputed on this rebuild (baseline)
    R4_hgb          revision-3 HGB settings on SD + F1 + F2 + F3 (data effect)
    R4_hgb_noF1/2/3 ablations (reported, never used for selection)
    R4_lgbm         LightGBM tuned by nested CV (inner GroupKFold(3), 25 TPE trials)
  exploratory   final tuner on all Palisades -> score Eaton ("second look");
                reverse transfer: tune and fit on Eaton -> score Palisades

Writes reports/active_fire/r4_<population>.json and data/active_fire/oof_r4[_regional]_*.parquet
and test_r4[_regional]_eaton.parquet (the app reads these).

    PYTHONPATH=src python scripts/active_fire/stage_r4.py --population dins [--trials 25]
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

from emberestimate.active_fire.dataset import DYNAMIC_FEATURES, STATIC_FEATURES, assemble_rows
from emberestimate.active_fire.features_r4 import (
    GEOMETRY_FEATURES,
    NEIGHBOUR_FEATURES,
    R4_FEATURES,
    VEGETATION_FEATURES,
)
from emberestimate.active_fire.modeling import (
    block_bootstrap,
    eligible_issues,
    lead_bins,
    macro,
    make_model,
    metrics,
    per_issue,
)

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire")
SD = STATIC_FEATURES + DYNAMIC_FEATURES
R4 = SD + R4_FEATURES
FAMILIES = {"F1": VEGETATION_FEATURES, "F2": NEIGHBOUR_FEATURES, "F3": GEOMETRY_FEATURES}
INNER_MIN = 20  # inner-validation issue eligibility (registered)
# Per-fold checkpoints: tuning is deterministic (TPE seed 0, deterministic LightGBM), so a run
# resumed after an interruption gives exactly the scores an uninterrupted run would.
CHECKPOINTS = DATA / "r4_checkpoints"


def load(fire: str, population: str) -> pd.DataFrame:
    frame = assemble_rows(fire, population=population)
    frame = frame[~frame["reached"]].reset_index(drop=True)
    static = pd.read_parquet(DATA / f"r4_static_{fire}.parquet")
    dynamic = pd.read_parquet(DATA / f"r4_dynamic_{fire}.parquet")
    frame = frame.merge(static, on="record_id", how="left", validate="many_to_one")
    frame = frame.merge(dynamic, on=["record_id", "issue"], how="left", validate="one_to_one")
    missing = frame[R4_FEATURES].isna().mean()
    print(fire, population, "rows", len(frame), "missing r4 share:",
          {k: round(float(v), 4) for k, v in missing.items() if v > 0}, flush=True)
    return frame


def issue_auc(y, score, issues, minimum) -> float:
    """Mean per-issue ROC-AUC over issues with enough of both classes (pooled if none)."""
    frame = pd.DataFrame({"y": y, "s": score, "i": issues})
    values = []
    for _, part in frame.groupby("i"):
        positives = part["y"].sum()
        if positives >= minimum and len(part) - positives >= minimum:
            values.append(roc_auc_score(part["y"], part["s"]))
    if values:
        return float(np.mean(values))
    return float(roc_auc_score(frame["y"], frame["s"])) if frame["y"].nunique() == 2 else 0.5


def lgbm(params: dict):
    import lightgbm as lgb

    # deterministic + force_col_wise: identical scores whatever the thread count (compute-only).
    return lgb.LGBMClassifier(**params, subsample_freq=1, random_state=0, n_jobs=4, verbose=-1,
                              deterministic=True, force_col_wise=True)


def tune(frame: pd.DataFrame, features: list[str], trials: int, seed: int = 0) -> dict:
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    x = frame[features].to_numpy(np.float32)
    y = frame["destroyed"].to_numpy()
    issues = frame["issue"].to_numpy()
    inner = list(GroupKFold(n_splits=3).split(x, groups=frame["block"]))

    def objective(trial):
        params = {
            "num_leaves": trial.suggest_int("num_leaves", 8, 64),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.1, log=True),
            "n_estimators": trial.suggest_int("n_estimators", 100, 800),
            "min_child_samples": trial.suggest_int("min_child_samples", 20, 400, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.5, 1.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.0, 10.0)}
        scores = []
        for train, valid in inner:
            model = lgbm(params).fit(x[train], y[train])
            scores.append(issue_auc(y[valid], model.predict_proba(x[valid])[:, 1],
                                    issues[valid], INNER_MIN))
        return float(np.mean(scores))

    study = optuna.create_study(direction="maximize",
                                sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=trials)
    return {"params": study.best_params, "inner_score": study.best_value}


def column_summary(frame, column, issues, probability=True) -> dict:
    rows = per_issue(frame, column, issues, probability=probability)
    return {"macro_roc_auc": macro(rows, "roc_auc"),
            "macro_average_precision": macro(rows, "average_precision"),
            "macro_recall_at_10pct": macro(rows, "recall_at_10pct"),
            "per_issue": [{k: (str(v) if k == "issue" else v) for k, v in r.items()}
                          for r in rows]}


def summarise(frame: pd.DataFrame, columns: list[str], reps: int) -> dict:
    issues = eligible_issues(frame)
    probability = {"distance_rank": False}
    models = {c: column_summary(frame, c, issues, probability.get(c, True)) for c in columns}
    sub = frame[frame["issue"].isin(issues)]
    pooled = {c: metrics(sub["destroyed"], sub[c], probability=probability.get(c, True))
              for c in columns}
    compare = [c for c in ("SD_hgb", "R4_lgbm", "R4_hgb", "distance_rank") if c in columns]
    boot = {"roc_auc_vs_SD_hgb": block_bootstrap(frame, compare, issues, reps=reps, seed=4),
            "recall_at_10pct_vs_SD_hgb": block_bootstrap(frame, compare, issues, reps=reps,
                                                         seed=5, key="recall_at_10pct")}
    return {"eligible_issues": [str(i) for i in issues], "at_risk_rows": int(len(frame)),
            "buildings": int(frame["record_id"].nunique()), "models": models,
            "pooled_eligible_rows": pooled, "bootstrap": boot,
            "by_hours_to_arrival": lead_bins(frame, columns, issues)}


def development(population: str, trials: int, reps: int) -> dict:
    suffix = "" if population == "dins" else f"_{population}"
    started = time.monotonic()
    frame = load("palisades", population)
    baseline = pd.read_parquet(DATA / f"oof{suffix}_palisades.parquet",
                               columns=["record_id", "issue", "SD_hgb", "S_hgb", "distance_rank"])
    frame = frame.merge(baseline, on=["record_id", "issue"], how="left", validate="one_to_one")
    if frame["SD_hgb"].isna().any():
        raise SystemExit("baseline scores missing: run stage3_dynamic.py first")
    folds = list(GroupKFold(n_splits=5).split(frame, groups=frame["block"]))
    y = frame["destroyed"].to_numpy()

    variants = {"R4_hgb": R4}
    variants |= {f"R4_hgb_no{name}": [f for f in R4 if f not in family]
                 for name, family in FAMILIES.items()}
    for column, features in variants.items():
        score = np.zeros(len(frame))
        for train, test in folds:
            model = make_model("hgb", features).fit(frame.loc[train, features], y[train])
            score[test] = model.predict_proba(frame.loc[test, features])[:, 1]
        frame[column] = score
        print(column, "done", f"{time.monotonic() - started:.0f} s", flush=True)

    tuned, score = [], np.zeros(len(frame))
    CHECKPOINTS.mkdir(parents=True, exist_ok=True)
    for k, (train, test) in enumerate(folds):
        checkpoint = CHECKPOINTS / f"{population}_fold{k + 1}_trials{trials}.json"
        if checkpoint.exists():
            saved = json.loads(checkpoint.read_text())
            if saved["rows"] != len(test):
                raise SystemExit(f"{checkpoint} does not match this fold; delete it and rerun")
            best = {"params": saved["params"], "inner_score": saved["inner_score"]}
            score[test] = saved["scores"]
        else:
            part = frame.loc[train].reset_index(drop=True)
            best = tune(part, R4, trials)
            model = lgbm(best["params"]).fit(part[R4].to_numpy(np.float32), part["destroyed"])
            score[test] = model.predict_proba(frame.loc[test, R4].to_numpy(np.float32))[:, 1]
            checkpoint.write_text(json.dumps(best | {"rows": int(len(test)),
                                                     "scores": score[test].tolist()}))
        tuned.append({"fold": k + 1} | best)
        print(f"R4_lgbm fold {k + 1}: inner {best['inner_score']:.4f} {best['params']} "
              f"{time.monotonic() - started:.0f} s", flush=True)
    frame["R4_lgbm"] = score

    columns = ["SD_hgb", "S_hgb", "distance_rank", "R4_hgb", "R4_hgb_noF1", "R4_hgb_noF2",
               "R4_hgb_noF3", "R4_lgbm"]
    report = {"fire": "palisades", "role": "development (out-of-fold)", "population": population,
              "protocol": "revision 4 (registered 2026-12-09)",
              "evaluation": "GroupKFold(5) over 937.5 m blocks; R4_lgbm tuned by nested "
                            f"GroupKFold(3), {trials} TPE trials per outer fold",
              "features": {"SD": SD, "R4_added": R4_FEATURES}, "tuned_per_fold": tuned,
              "trials": trials, "reps": reps}
    report |= summarise(frame, columns, reps)
    keep = ["record_id", "issue", "block", "destroyed", "d_known_m", *columns, *R4_FEATURES]
    frame[keep].to_parquet(DATA / f"oof_r4{suffix}_palisades.parquet")
    report["seconds"] = round(time.monotonic() - started)
    return report


def transfer(population: str, trials: int, reps: int, train_fire: str, test_fire: str) -> dict:
    """Exploratory: tune on all of ``train_fire`` (inner GroupKFold(3)), refit, score the other."""
    suffix = "" if population == "dins" else f"_{population}"
    train = load(train_fire, population)
    test = load(test_fire, population)
    CHECKPOINTS.mkdir(parents=True, exist_ok=True)
    checkpoint = CHECKPOINTS / f"{population}_final_{train_fire}_trials{trials}.json"
    if checkpoint.exists():
        best = json.loads(checkpoint.read_text())
    else:
        best = tune(train, R4, trials)
        checkpoint.write_text(json.dumps(best))
    model = lgbm(best["params"]).fit(train[R4].to_numpy(np.float32), train["destroyed"])
    test["R4_lgbm"] = model.predict_proba(test[R4].to_numpy(np.float32))[:, 1]
    hgb = make_model("hgb", R4).fit(train[R4], train["destroyed"])
    test["R4_hgb"] = hgb.predict_proba(test[R4])[:, 1]
    base = make_model("hgb", SD).fit(train[SD], train["destroyed"])
    test["SD_hgb"] = base.predict_proba(test[SD])[:, 1]
    static = make_model("hgb", STATIC_FEATURES).fit(train[STATIC_FEATURES], train["destroyed"])
    test["S_hgb"] = static.predict_proba(test[STATIC_FEATURES])[:, 1]
    test["distance_rank"] = -test["d_known_m"]
    columns = ["SD_hgb", "S_hgb", "distance_rank", "R4_hgb", "R4_lgbm"]
    if test_fire == "eaton":
        keep = ["record_id", "issue", "block", "destroyed", "d_known_m", *columns]
        test[keep].to_parquet(DATA / f"test_r4{suffix}_eaton.parquet")
    report = {"train_fire": train_fire, "test_fire": test_fire, "population": population,
              "role": "exploratory (Eaton was already used once under revision 3)",
              "final_params": best["params"], "inner_score": best["inner_score"],
              "train_rows": int(len(train)), "trials": trials, "reps": reps}
    report |= summarise(test, columns, reps)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--population", choices=["dins", "regional"], default="dins")
    parser.add_argument("--trials", type=int, default=25)
    parser.add_argument("--reps", type=int, default=1000)
    parser.add_argument("--skip-transfer", action="store_true")
    arguments = parser.parse_args()
    REPORT.mkdir(parents=True, exist_ok=True)
    path = REPORT / f"r4_{arguments.population}.json"
    trials, reps, population = arguments.trials, arguments.reps, arguments.population
    report = json.loads(path.read_text()) if path.exists() else {}
    # Keep only sections computed with the same settings (a smoke run never counts).
    report = {k: v for k, v in report.items()
              if v.get("trials") == trials and v.get("reps") == reps}
    suffix = "" if population == "dins" else f"_{population}"
    if "development" not in report or not (DATA / f"oof_r4{suffix}_palisades.parquet").exists():
        report = {"development": development(population, trials, reps)}
        path.write_text(json.dumps(report, indent=2, default=str) + "\n")
    _print(report["development"])
    if arguments.skip_transfer:
        return
    for key, (train_fire, test_fire) in {"eaton_second_look": ("palisades", "eaton"),
                                         "reverse_transfer": ("eaton", "palisades")}.items():
        if key not in report:
            report[key] = transfer(population, trials, reps, train_fire, test_fire)
            path.write_text(json.dumps(report, indent=2, default=str) + "\n")
        _print(report[key])


def _print(section: dict):
    for column, model in section["models"].items():
        print(f"  {column:14s} macro AUC {model['macro_roc_auc']:.4f} "
              f"R@10 {model['macro_recall_at_10pct']:.3f}", flush=True)
    for key, value in section["bootstrap"]["roc_auc_vs_SD_hgb"].items():
        if "minus" in key:
            print(f"  {key}: CI {value['ci95'][0]:+.4f} .. {value['ci95'][1]:+.4f} "
                  f"(P>0 {value['share_above_zero']:.2f})", flush=True)


if __name__ == "__main__":
    main()
