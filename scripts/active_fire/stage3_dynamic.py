"""Stage 3: forecast-time models on Palisades (development), out-of-fold by 937.5 m block.

Writes reports/active_fire/stage3_palisades[_regional].json and
data/active_fire/oof[_regional]_palisades.parquet.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.model_selection import GroupKFold

from emberestimate.active_fire.dataset import DYNAMIC_FEATURES, STATIC_FEATURES, assemble_rows
from emberestimate.active_fire.modeling import (
    MODEL_SPECS,
    SCORE_COLUMNS,
    eligible_issues,
    make_model,
    summarise,
)

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire")
SETS = {"S": STATIC_FEATURES, "D": DYNAMIC_FEATURES, "SD": STATIC_FEATURES + DYNAMIC_FEATURES}


def main(population: str, reps: int):
    suffix = "" if population == "dins" else f"_{population}"
    frame = assemble_rows("palisades", population=population)
    frame = frame[~frame["reached"]].reset_index(drop=True)
    folds = list(GroupKFold(n_splits=5).split(frame, groups=frame["block"]))
    for column, (name, kind) in MODEL_SPECS.items():
        features = SETS[name]
        score = np.zeros(len(frame))
        for train, test in folds:
            model = make_model(kind, features).fit(frame.loc[train, features],
                                                   frame.loc[train, "destroyed"])
            score[test] = model.predict_proba(frame.loc[test, features])[:, 1]
        frame[column] = score
        print(column, "done", flush=True)
    frame["distance_rank"] = -frame["d_known_m"]
    report = {"fire": "palisades", "role": "development", "population": population,
              "evaluation": "out-of-fold, GroupKFold(5) over 937.5 m blocks"}
    report |= summarise(frame, eligible_issues(frame), reps=reps)
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"stage3_palisades{suffix}.json").write_text(
        json.dumps(report, indent=2, default=str) + "\n")
    frame.to_parquet(DATA / f"oof{suffix}_palisades.parquet")
    for column in SCORE_COLUMNS:
        model = report["models"][column]
        print(f"{column:14s} macro AUC {model['macro_roc_auc']:.4f} "
              f"R@10 {model['macro_recall_at_10pct']:.3f}")
    print(json.dumps(report["bootstrap"]["roc_auc_vs_S_logistic"]["SD_logistic_minus_S_logistic"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--population", choices=["dins", "regional"], default="dins")
    parser.add_argument("--reps", type=int, default=1000)
    arguments = parser.parse_args()
    main(arguments.population, arguments.reps)
