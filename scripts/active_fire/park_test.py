"""Protocol revision 5 (+ amendment 1): the Park Fire as a clean third-fire test.

Two steps, run in order:

  fit     LA only. Pools the at-risk rows of Palisades and Eaton, runs the revision-4 tuner once
          per population (issue key = fire + issue time), refits every model on all pooled rows
          and freezes them under outputs/active_fire/models_r5/ with a SHA-256 manifest. No
          Park file is read.
  score   Park, once. Refuses to run if reports/active_fire/park_test.json exists or if the
          frozen models changed since `fit`. Outcomes are first read here.

Models (registered): R5_lgbm (LightGBM, SD + F1 + F2 + F3, tuned), SD_hgb (revision-3 HGB on SD),
S_hgb (context), distance_rank (unfitted), and the amendment-1 footprint-free pair
R5_lgbm_noFP / SD_hgb_noFP (no footprint-derived input, R5_lgbm hyperparameters reused).

    PYTHONPATH=src python scripts/active_fire/park_test.py fit [--trials 25]
    PYTHONPATH=src python scripts/active_fire/park_test.py score
"""

import argparse
import hashlib
import json
import pickle
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage_r4 import R4, SD, column_summary, lgbm, load, tune  # noqa: E402

from emberestimate.active_fire.dataset import STATIC_FEATURES  # noqa: E402
from emberestimate.active_fire.features_r4 import NEIGHBOUR_FEATURES  # noqa: E402
from emberestimate.active_fire.modeling import (  # noqa: E402
    block_bootstrap,
    eligible_issues,
    lead_bins,
    make_model,
    metrics,
)

DATA = Path("data/active_fire")
MODELS = Path("outputs/active_fire/models_r5")
REPORT = Path("reports/active_fire/park_test.json")
CHECKPOINTS = DATA / "r5_checkpoints"
LA_FIRES = ("palisades", "eaton")
POPULATIONS = ("dins", "regional")
# Amendment 1: every input that depends on the footprint layer.
FOOTPRINT_DERIVED = ["footprint_area_m2", "nn_building_dist_m", "bld_count_r30",
                     "bld_count_r100", "bld_count_r300", *NEIGHBOUR_FEATURES]
R5 = R4
R5_NOFP = [f for f in R5 if f not in FOOTPRINT_DERIVED]
SD_NOFP = [f for f in SD if f not in FOOTPRINT_DERIVED]
COLUMNS = ["SD_hgb", "R5_lgbm", "S_hgb", "distance_rank", "SD_hgb_noFP", "R5_lgbm_noFP"]
PROBABILITY = {"distance_rank": False}


def pooled(population: str) -> pd.DataFrame:
    frames = [load(fire, population).assign(fire=fire) for fire in LA_FIRES]
    frame = pd.concat(frames, ignore_index=True)
    # Registered issue key: the two LA fires' overlapping hours are never one issue.
    frame["issue"] = frame["fire"] + "|" + frame["issue"].astype(str)
    return frame


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fit(trials: int):
    MODELS.mkdir(parents=True, exist_ok=True)
    CHECKPOINTS.mkdir(parents=True, exist_ok=True)
    manifest = {"fitted_at_utc": datetime.now(UTC).isoformat(), "trials": trials,
                "train_fires": list(LA_FIRES), "populations": {}}
    for population in POPULATIONS:
        started = time.monotonic()
        train = pooled(population)
        y = train["destroyed"].to_numpy()
        checkpoint = CHECKPOINTS / f"tune_{population}_trials{trials}.json"
        if checkpoint.exists():
            best = json.loads(checkpoint.read_text())
        else:
            best = tune(train, R5, trials)
            checkpoint.write_text(json.dumps(best))
        print(population, "tuned", best, f"{time.monotonic() - started:.0f} s", flush=True)
        specs = {
            "R5_lgbm": (lgbm(best["params"]), R5),
            "R5_lgbm_noFP": (lgbm(best["params"]), R5_NOFP),
            "SD_hgb": (make_model("hgb", SD), SD),
            "SD_hgb_noFP": (make_model("hgb", SD_NOFP), SD_NOFP),
            "S_hgb": (make_model("hgb", STATIC_FEATURES), STATIC_FEATURES),
        }
        files = {}
        for name, (model, features) in specs.items():
            x = train[features].to_numpy(np.float32) if name.startswith("R5") else train[features]
            model.fit(x, y)
            path = MODELS / f"{population}_{name}.pkl"
            with path.open("wb") as stream:
                pickle.dump({"model": model, "features": features, "population": population,
                             "trained_on": list(LA_FIRES)}, stream)
            files[name] = {"path": str(path), "sha256": sha256(path), "features": features}
            print(population, name, "fitted", f"{time.monotonic() - started:.0f} s", flush=True)
        manifest["populations"][population] = {
            "train_rows": int(len(train)), "train_buildings": int(train["record_id"].nunique()),
            "train_issue_keys": int(train["issue"].nunique()),
            "tuned_params": best["params"], "inner_score": best["inner_score"], "models": files}
    (MODELS / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("frozen:", MODELS / "manifest.json")


def summarise(frame: pd.DataFrame, reps: int) -> dict:
    issues = eligible_issues(frame)
    out = {"eligible_issues": [str(i) for i in issues], "at_risk_rows": int(len(frame)),
           "buildings": int(frame["record_id"].nunique()),
           "issues_scored": int(frame["issue"].nunique())}
    if len(issues) < 2:
        out["evaluable"] = False
        return out
    out["evaluable"] = True
    out["models"] = {c: column_summary(frame, c, issues, PROBABILITY.get(c, True))
                     for c in COLUMNS}
    sub = frame[frame["issue"].isin(issues)]
    out["pooled_eligible_rows"] = {c: metrics(sub["destroyed"], sub[c],
                                              probability=PROBABILITY.get(c, True))
                                   for c in COLUMNS}
    primary = ["SD_hgb", "R5_lgbm", "distance_rank"]
    out["bootstrap"] = {
        "roc_auc_vs_SD_hgb": block_bootstrap(frame, primary, issues, reps=reps, seed=4),
        "recall_at_10pct_vs_SD_hgb": block_bootstrap(frame, primary, issues, reps=reps, seed=5,
                                                     key="recall_at_10pct"),
        "roc_auc_vs_distance": block_bootstrap(frame, ["distance_rank", "R5_lgbm"], issues,
                                               reps=reps, seed=4),
        "recall_at_10pct_vs_distance": block_bootstrap(frame, ["distance_rank", "R5_lgbm"],
                                                       issues, reps=reps, seed=5,
                                                       key="recall_at_10pct"),
        "footprint_free_roc_auc": block_bootstrap(frame, ["SD_hgb_noFP", "R5_lgbm_noFP"],
                                                  issues, reps=reps, seed=4)}
    out["by_hours_to_arrival"] = lead_bins(frame, COLUMNS, issues)
    return out


def difference(section: dict, plus: str, minus: str, boot: str) -> dict:
    point = (section["models"][plus]["macro_roc_auc"]
             - section["models"][minus]["macro_roc_auc"])
    ci = section["bootstrap"][boot][f"{plus}_minus_{minus}"]
    return {"difference": point, "ci95": ci["ci95"], "share_above_zero": ci["share_above_zero"],
            "supported": ci["ci95"][0] > 0}


def score(reps: int):
    if REPORT.exists():
        raise SystemExit(f"{REPORT} exists: Park was already scored once (protocol revision 5).")
    manifest = json.loads((MODELS / "manifest.json").read_text())
    for population in POPULATIONS:
        for entry in manifest["populations"][population]["models"].values():
            if sha256(Path(entry["path"])) != entry["sha256"]:
                raise SystemExit(f"{entry['path']} changed after fitting; refusing to score.")
    report = {"fire": "park", "role": "test (scored once)",
              "protocol": "revision 5 + amendment 1", "scored_at_utc": datetime.now(UTC)
              .isoformat(), "models_fitted_at_utc": manifest["fitted_at_utc"],
              "primary": "R5_lgbm minus SD_hgb, mean per-issue ROC-AUC over eligible issue "
                         "times, Park inspected homes", "populations": {}}
    for population in POPULATIONS:
        suffix = "" if population == "dins" else f"_{population}"
        test = load("park", population)
        for name, entry in manifest["populations"][population]["models"].items():
            with Path(entry["path"]).open("rb") as stream:
                bundle = pickle.load(stream)
            features = bundle["features"]
            x = test[features].to_numpy(np.float32) if name.startswith("R5") else test[features]
            test[name] = bundle["model"].predict_proba(x)[:, 1]
        test["distance_rank"] = -test["d_known_m"]
        keep = ["record_id", "issue", "block", "destroyed", "inspected", "d_known_m",
                "hours_to_arrival", *COLUMNS]
        test[keep].to_parquet(DATA / f"test_r5{suffix}_park.parquet")
        section = {"population": population} | summarise(test, reps)
        section["imputed_footprint_area_share"] = float(
            test.drop_duplicates("record_id")["footprint_area_m2"].isna().mean())
        if section["evaluable"]:
            section["primary_like"] = difference(section, "R5_lgbm", "SD_hgb",
                                                 "roc_auc_vs_SD_hgb")
            section["vs_distance"] = difference(section, "R5_lgbm", "distance_rank",
                                                "roc_auc_vs_distance")
            section["footprint_free"] = difference(section, "R5_lgbm_noFP", "SD_hgb_noFP",
                                                   "footprint_free_roc_auc")
            for column in COLUMNS:
                model = section["models"][column]
                print(population, f"{column:14s} macro AUC {model['macro_roc_auc']:.4f} "
                                  f"R@10 {model['macro_recall_at_10pct']:.3f}", flush=True)
        else:
            print(population, "not evaluable:", len(section["eligible_issues"]),
                  "eligible issue times", flush=True)
        report["populations"][population] = section
    dins = report["populations"]["dins"]
    report["primary_result"] = dins.get("primary_like", {"evaluable": False})
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report["primary_result"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["fit", "score"])
    parser.add_argument("--trials", type=int, default=25)
    parser.add_argument("--reps", type=int, default=1000)
    arguments = parser.parse_args()
    fit(arguments.trials) if arguments.step == "fit" else score(arguments.reps)
