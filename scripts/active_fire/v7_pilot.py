"""Revision 7 pilot: exploratory, development fires only (Camp is never read).

Leave-one-fire-out over the development fires (the revision 4 development fires with at-risk
rows plus Mountain, development data since its single revision 4 test). Every target fire is
scored by each variant fitted on the other fires; variant = training weights x learner x
feature set (see emberestimate.active_fire.v7). Saves the scores to
data/active_fire/multi/v7_pilot/<fire>_<population>.parquet (git-ignored) so averages of
variants can be compared afterwards, and writes reports/active_fire/v7_pilot_<population>.json.

Pilot 1 (four targets, weights only):
    --targets palisades eaton woolsey mountain \
    --variants W0_V4_hgb W1_V4_hgb W2_V4_hgb W1_V7_hgb W1_V7_logistic
Pilot 2 (all targets): the default variant list.
"""

import argparse
import json
import time
from pathlib import Path

import pandas as pd

from emberestimate.active_fire import pooled, v7
from emberestimate.active_fire.fires import MULTI

REPORT = Path("reports/active_fire")
OUT = MULTI / "v7_pilot"
WEIGHTS = {"W0": "rev4", "W1": "bal_sqrt_destroyed", "W2": "bal_equal", "W3": "bal_sqrt_rows"}
# name -> (learner, feature set, hgb settings, monotone set); the prefix gives the weights.
VARIANTS = {
    "V4_logistic": ("logistic", "V4", None, None),
    "V4_hgb": ("hgb", "V4", "base", "base"),
    "R3_hgb": ("hgb", "R3", "base", "none"),  # revision 3 features = R3_pooled with W0
    "V7_hgb": ("hgb", "V7", "base", "rel"),
    "V7_logistic": ("logistic", "V7", None, None),
    "V4_hgb_strong": ("hgb", "V4", "strong", "base"),
    "V4_hgb_plus": ("hgb", "V4", "base", "plus"),
    "V4n_hgb": ("hgb", "V4n", "base", "base"),
    # pilot 4: issue-stratified (conditional) logistic on within-issue pairs; the weight
    # prefix only picks the training sample (W2: every destroyed row kept)
    "PL_lin": ("pair_lin", "V4", None, None),
    "PL_spl": ("pair_spl", "V4", None, None),
    "PL_lin7": ("pair_lin", "V7", None, None),
}
DEFAULT = ["W0_V4_logistic", "W0_V4_hgb", "W0_R3_hgb", "W0_V7_hgb", "W0_V7_logistic",
           "W0_V4_hgb_strong", "W0_V4_hgb_plus", "W0_V4n_hgb", "W3_V4_hgb", "W2_V4_hgb",
           "W2_V4_logistic"]


def spec(name: str):
    prefix, rest = name.split("_", 1)
    return WEIGHTS[prefix], VARIANTS[rest]


def main(population: str, targets: list[str] | None, variants: list[str]):
    started = time.time()
    frames = {}
    for fire in [*pooled.usable_fires(), "mountain"]:
        frame = pooled.load_rows(fire, population)
        if len(frame):
            frames[fire] = v7.add_relative(frame)
    fires = list(frames)
    targets = targets or fires
    pool = v7.Pool(frames)
    print(population, "fires", fires, "destroyed homes", pool.destroyed, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for target in targets:
        others = [f for f in fires if f != target]
        frame = frames[target]
        for scheme in dict.fromkeys(spec(v)[0] for v in variants):
            train = pool.rows(others, scheme)
            for name in variants:
                weights, (learner, features, hgb, monotone) = spec(name)
                if weights == scheme:
                    model = v7.fit(learner, v7.FEATURES[features], train, hgb or "base",
                                   monotone or "base")
                    frame[name] = model.predict(frame).astype("float32")
            del train
        columns = ["distance", *variants]
        path = OUT / f"{target}_{population}.parquet"
        saved = frame[["record_id", "issue", "destroyed", *columns]]
        if path.exists():  # a later pilot adds its variants to the scores already saved
            earlier = pd.read_parquet(path)
            if not (earlier["record_id"].equals(saved["record_id"])
                    and earlier["issue"].equals(saved["issue"])):
                raise SystemExit(f"{path}: saved rows differ from the rows loaded now")
            saved = earlier.drop(columns=[c for c in columns if c in earlier]).join(
                saved[columns])
        saved.to_parquet(path)
        metrics = pooled.fire_metrics(frame, columns)
        row = {"eligible_issues": metrics["eligible_issues"],
               "destroyed_buildings": metrics["destroyed_buildings"]}
        if metrics["eligible_issues"]:
            for column in columns:
                row[column] = {"macro_roc_auc": metrics[column]["macro_roc_auc"],
                               **v7.extra_metrics(frame, column)}
        results[target] = row
        print(f"{target} ({time.time() - started:.0f} s) issues {row['eligible_issues']}",
              flush=True)
        for column in columns if metrics["eligible_issues"] else []:
            m = row[column]
            early = m["early_auc"] if m["early_auc"] is not None else float("nan")
            print(f"  {column:17s} AUC {m['macro_roc_auc']:.3f}  weighted "
                  f"{m['destruction_weighted_auc']:.3f}  early {early:.3f}  arrival recall "
                  f"{m['arrival_recall']:.0%}", flush=True)
        frames[target] = frame.drop(columns=variants)

    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"v7_pilot_{population}.json").write_text(json.dumps({
        "status": "exploratory pilot before revision 7 was registered; Camp never read",
        "population": population, "targets": targets, "training_fires": fires,
        "destroyed_homes": pool.destroyed, "variants": variants, "results": results,
        "runtime_seconds": round(time.time() - started)}, indent=1, default=str) + "\n")


# Averages of saved variant scores: "mean" averages probabilities, "rank" averages each
# member's percentile among the homes still ahead at the same issue time.
COMBINATIONS = {
    "E_V4": ("mean", ["W0_V4_logistic", "W0_V4_hgb"]),  # revision 4 V4_ensemble
    "R_V4": ("rank", ["W0_V4_logistic", "W0_V4_hgb"]),
    "R_V4_R3": ("rank", ["W0_V4_logistic", "W0_V4_hgb", "W0_R3_hgb"]),
    "R_V4_V7": ("rank", ["W0_V4_logistic", "W0_V4_hgb", "W0_V7_hgb"]),
    "R_V4_dist": ("rank", ["W0_V4_logistic", "W0_V4_hgb", "distance"]),
    "E_V7": ("mean", ["W0_V7_logistic", "W0_V7_hgb"]),
    "R_V7_R3": ("rank", ["W0_V7_logistic", "W0_V7_hgb", "W0_R3_hgb"]),
    "E_W2": ("mean", ["W2_V4_logistic", "W2_V4_hgb"]),
    "R_mix": ("rank", ["W0_V4_logistic", "W0_V4_hgb", "W2_V4_hgb", "W0_R3_hgb"]),
    "R_hgb": ("rank", ["W0_V4_hgb", "W0_V7_hgb", "W0_R3_hgb", "W0_V4_hgb_plus",
                       "W0_V4n_hgb", "W2_V4_hgb"]),
    # pilot 3: class-balanced, equal fire weights (W2) with the other feature sets
    "E_W2_V7": ("mean", ["W2_V7_logistic", "W2_V7_hgb"]),
    "E_W2_lin4_hgb7": ("mean", ["W2_V4_logistic", "W2_V7_hgb"]),
    "R_W2": ("rank", ["W2_V4_logistic", "W2_V4_hgb"]),
    "R_W2_V7": ("rank", ["W2_V4_logistic", "W2_V4_hgb", "W2_V7_hgb"]),
    "R_W2_R3": ("rank", ["W2_V4_logistic", "W2_V4_hgb", "W2_R3_hgb"]),
    "R_W2_dist": ("rank", ["W2_V4_logistic", "W2_V4_hgb", "distance"]),
    "E_W2_plus": ("mean", ["W2_V4_logistic", "W2_V4_hgb_plus"]),
    # pilot 4
    "R_PLs_hgb7": ("rank", ["W2_PL_spl", "W2_V7_hgb"]),
    "R_PLs_hgb4": ("rank", ["W2_PL_spl", "W2_V4_hgb"]),
    "R_PLs_W2": ("rank", ["W2_PL_spl", "W2_V4_logistic", "W2_V4_hgb"]),
    "R_PLs_dist": ("rank", ["W2_PL_spl", "distance"]),
    "R_PLl_hgb7": ("rank", ["W2_PL_lin", "W2_V7_hgb"]),
}


def summarize(population: str):
    """Per-fire and mean metrics of every saved variant and of the COMBINATIONS."""
    import numpy as np
    import pandas as pd

    per_fire = {}
    for path in sorted(OUT.glob(f"*_{population}.parquet")):
        fire = path.name.removesuffix(f"_{population}.parquet")
        frame = pd.read_parquet(path)
        for name, (how, members) in COMBINATIONS.items():
            if not set(members) <= set(frame.columns):
                continue
            if how == "mean":
                frame[name] = frame[members].mean(axis=1)
            else:
                frame[name] = sum(v7.issue_rank(frame, m) for m in members) / len(members)
        columns = [c for c in frame.columns if c not in ("record_id", "issue", "destroyed")]
        metrics = pooled.fire_metrics(frame, columns)
        if not metrics["eligible_issues"]:
            continue
        per_fire[fire] = {c: {"auc": metrics[c]["macro_roc_auc"],
                              **v7.extra_metrics(frame, c)} for c in columns}
    columns = list(next(iter(per_fire.values())))
    rows = []
    for column in columns:
        row = {"model": column}
        for label, fires in (("mean11", list(per_fire)),
                             ("mean10", [f for f in per_fire if f != "mountain"]),
                             ("big5", ["woolsey", "palisades", "eaton", "mountain", "airport"])):
            row[label] = np.mean([per_fire[f][column]["auc"] for f in fires if f in per_fire])
        for key in ("destruction_weighted_auc", "early_auc", "arrival_recall"):
            values = [per_fire[f][column][key] for f in per_fire
                      if per_fire[f][column][key] is not None]
            row[key.replace("destruction_weighted_auc", "weighted")] = np.mean(values)
        row.update({f: per_fire[f][column]["auc"] for f in per_fire})
        rows.append(row)
    table = pd.DataFrame(rows).set_index("model").sort_values("mean11", ascending=False)
    pd.set_option("display.width", 250)
    print(population, "(mean11 = all fires with eligible issues; mean10 = without Mountain)")
    print(table.round(3).to_string())
    (REPORT / f"v7_pilot_summary_{population}.json").write_text(
        table.round(4).to_json(orient="index", indent=1) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--population", choices=["regional", "inspected"], default="regional")
    parser.add_argument("--targets", nargs="*", default=None)
    parser.add_argument("--variants", nargs="*", default=DEFAULT)
    parser.add_argument("--summarize", action="store_true",
                        help="only summarise the saved scores (variants and averages)")
    arguments = parser.parse_args()
    if arguments.summarize:
        summarize(arguments.population)
    else:
        main(arguments.population, arguments.targets, arguments.variants)
