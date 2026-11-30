"""Protocol revision 3 test: refit on all Palisades at-risk rows, score Eaton once.

A lock (reports/active_fire/eaton_test.json) prevents a second scoring. Writes
reports/active_fire/eaton_test.json, data/active_fire/test[_regional]_eaton.parquet and the
fitted models under outputs/active_fire/models/ (all local except the report).
"""

import json
import pickle
from datetime import UTC, datetime
from pathlib import Path

from emberestimate.active_fire.dataset import DYNAMIC_FEATURES, STATIC_FEATURES, assemble_rows
from emberestimate.active_fire.modeling import (
    MODEL_SPECS,
    SCORE_COLUMNS,
    eligible_issues,
    make_model,
    summarise,
)

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire/eaton_test.json")
MODELS = Path("outputs/active_fire/models")
SETS = {"S": STATIC_FEATURES, "D": DYNAMIC_FEATURES, "SD": STATIC_FEATURES + DYNAMIC_FEATURES}


def score_population(population: str) -> dict:
    suffix = "" if population == "dins" else f"_{population}"
    train = assemble_rows("palisades", population=population)
    train = train[~train["reached"]].reset_index(drop=True)
    test = assemble_rows("eaton", population=population)
    test = test[~test["reached"]].reset_index(drop=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    for column, (name, kind) in MODEL_SPECS.items():
        features = SETS[name]
        model = make_model(kind, features).fit(train[features], train["destroyed"])
        test[column] = model.predict_proba(test[features])[:, 1]
        with (MODELS / f"{population}_{column}.pkl").open("wb") as stream:
            pickle.dump({"model": model, "features": features, "trained_on": "palisades",
                         "population": population}, stream)
    test["distance_rank"] = -test["d_known_m"]
    test.to_parquet(DATA / f"test{suffix}_eaton.parquet")
    result = {"population": population, "train_rows": int(len(train)),
              "train_destroyed_rate": float(train["destroyed"].mean())}
    result |= summarise(test, eligible_issues(test), reps=1000)
    return result


def main():
    if REPORT.exists():
        raise SystemExit(f"{REPORT} exists: Eaton was already scored once (protocol revision 3).")
    started = datetime.now(UTC).isoformat()
    report = {"fire": "eaton", "role": "test (scored once)", "protocol": "revision 3 + amendment 1",
              "scored_at_utc": started, "primary": "SD_logistic minus S_logistic, mean ROC-AUC "
                                                    "over eligible issue times, DINS population",
              "populations": {}}
    for population in ("dins", "regional"):
        report["populations"][population] = score_population(population)
        models = report["populations"][population]["models"]
        for column in SCORE_COLUMNS:
            print(population, f"{column:14s} macro AUC {models[column]['macro_roc_auc']:.4f} "
                              f"R@10 {models[column]['macro_recall_at_10pct']:.3f}", flush=True)
    primary = report["populations"]["dins"]["bootstrap"]["roc_auc_vs_S_logistic"][
        "SD_logistic_minus_S_logistic"]
    point = (report["populations"]["dins"]["models"]["SD_logistic"]["macro_roc_auc"]
             - report["populations"]["dins"]["models"]["S_logistic"]["macro_roc_auc"])
    report["primary_result"] = {"difference": point, "ci95": primary["ci95"],
                                "supported": primary["ci95"][0] > 0}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report["primary_result"], indent=2))


if __name__ == "__main__":
    main()
