"""Registered secondary comparison of protocol revision 4: R4-LGBM minus the distance ranking.

``stage_r4.py`` bootstraps every model against SD-HGB. The protocol also lists R4-LGBM − distance
ranking as a secondary comparison; this script computes it from the saved score files with the
same block resamples (same seeds: 4 for AUC, 5 for Recall@10%) and writes
``reports/active_fire/r4_{population}_secondary.json``. It only reads score files, so it can run
while ``stage_r4.py`` is still working on other sections.

    PYTHONPATH=src .venv/bin/python scripts/active_fire/r4_secondary.py --population dins
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from emberestimate.active_fire.modeling import block_bootstrap, eligible_issues, macro, per_issue

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire")
COLUMNS = ["distance_rank", "R4_lgbm"]  # the first column is the reference


def compare(frame: pd.DataFrame, reps: int) -> dict:
    issues = eligible_issues(frame)
    point = {}
    for key in ("roc_auc", "recall_at_10pct"):
        values = {c: macro(per_issue(frame, c, issues, probability=False), key) for c in COLUMNS}
        point[key] = values["R4_lgbm"] - values["distance_rank"]
    boot = {
        "roc_auc": block_bootstrap(frame, COLUMNS, issues, reps=reps, seed=4),
        "recall_at_10pct": block_bootstrap(frame, COLUMNS, issues, reps=reps, seed=5,
                                           key="recall_at_10pct"),
    }
    out = {"eligible_issues": len(issues), "reps": reps}
    for key, result in boot.items():
        diff = result["R4_lgbm_minus_distance_rank"]
        out[key] = {"difference": point[key], "ci95": diff["ci95"],
                    "share_above_zero": diff["share_above_zero"],
                    "supported": diff["ci95"][0] > 0}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--population", choices=["dins", "regional"], default="dins")
    parser.add_argument("--reps", type=int, default=1000)
    arguments = parser.parse_args()
    suffix = "" if arguments.population == "dins" else f"_{arguments.population}"
    files = {"development": DATA / f"oof_r4{suffix}_palisades.parquet",
             "eaton_second_look": DATA / f"test_r4{suffix}_eaton.parquet"}
    report = {"comparison": "R4_lgbm minus distance_rank (registered secondary, revision 4)"}
    for section, path in files.items():
        if not path.exists():
            print(f"{section}: {path} missing, skipped")
            continue
        frame = pd.read_parquet(path, columns=["record_id", "issue", "block", "destroyed",
                                               *COLUMNS])
        report[section] = compare(frame, arguments.reps)
        auc = report[section]["roc_auc"]
        print(f"{section}: R4_lgbm - distance {auc['difference']:+.4f} "
              f"CI {auc['ci95'][0]:+.4f} .. {auc['ci95'][1]:+.4f}", flush=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    path = REPORT / f"r4_{arguments.population}_secondary.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
