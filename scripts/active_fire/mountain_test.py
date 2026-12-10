"""Protocol revision 4 primary test: score the Mountain fire once.

Reads the model chosen on the development fires (reports/active_fire/
multifire_development_regional.json, selection rule of revision 4), refits it on every usable
development fire (pooled, 1/sqrt(at-risk rows) weights, at most 100,000 rows per fire, seed 0),
fits the revision 3 model on Palisades alone, and scores Mountain in the regional (primary) and
inspected (secondary) populations.

A lock (reports/active_fire/mountain_test.json) prevents a second scoring; a marker written
before any Mountain row is read (mountain_test.started) makes an interrupted run visible.
Writes the report and data/active_fire/multi/mountain/scores_<population>.parquet (git-ignored).
"""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import pooled
from emberestimate.active_fire.fires import REGISTRY, fire_dir

REPORT = Path("reports/active_fire/mountain_test.json")
STARTED = REPORT.with_suffix(".started")
DEVELOPMENT_REPORT = Path("reports/active_fire/multifire_development_regional.json")
REPS = 1000
FIRE = "mountain"  # the revision 4 test fire (Camp, role "test" too, is revision 7)


def probability_metrics(frame: pd.DataFrame, column: str) -> dict:
    """Brier score and calibration slope/intercept over the rows of eligible issues."""
    from sklearn.linear_model import LogisticRegression

    sub = frame[frame["issue"].isin(pooled.eligible(frame))]
    if sub.empty:
        return {}
    y = sub["destroyed"].to_numpy().astype(int)
    p = np.clip(sub[column].to_numpy().astype(float), 1e-6, 1 - 1e-6)
    logit = np.log(p / (1 - p)).reshape(-1, 1)
    fit = LogisticRegression(penalty=None).fit(logit, y)
    return {"brier": float(np.mean((p - y) ** 2)),
            "brier_base_rate": float(np.mean((y.mean() - y) ** 2)),
            "calibration_slope": float(fit.coef_[0, 0]),
            "calibration_intercept": float(fit.intercept_[0]),
            "mean_predicted": float(p.mean()), "observed_rate": float(y.mean()), "rows": len(y)}


def score_population(population: str, fires: list[str], selected: str) -> dict:
    started = time.time()
    kinds = ["V4_logistic", "V4_hgb"] if selected == "V4_ensemble" else [selected]
    samples, sizes, palisades = {}, {}, None
    for fire in fires:  # keep only the training sample of each fire (memory)
        frame = pooled.load_rows(fire, population)
        if frame.empty:  # no at-risk rows (D043)
            continue
        sizes[fire] = len(frame)
        samples[fire] = pooled.sample(frame)
        if fire == "palisades":
            palisades = frame
        del frame
    train = pooled.pool(samples, sizes)
    del samples
    models = {kind: pooled.fit(kind, train) for kind in kinds}
    r3 = pooled.fit("R3_palisades", palisades.assign(weight=1.0))
    train_summary = {"rows": int(len(train)), "fires": fires,
                     "at_risk_rows_per_fire": sizes,
                     "palisades_rows_for_R3": int(len(palisades))}
    del train, palisades

    target = pooled.load_rows(FIRE, population)
    for kind, model in models.items():
        target[kind] = model.predict(target)
    if selected == "V4_ensemble":
        target["V4_ensemble"] = (target["V4_logistic"] + target["V4_hgb"]) / 2
    target["R3_palisades"] = r3.predict(target)
    columns = list(dict.fromkeys([selected, *kinds, "R3_palisades", "distance"]))
    metrics = pooled.fire_metrics(target, columns)
    frames = {FIRE: target}
    result = {
        "population": population, "train": train_summary, "metrics": metrics,
        "bootstrap_vs_distance": pooled.stratified_bootstrap(
            frames, [selected, "R3_palisades", "distance"], REPS, seed=0, base="distance"),
        "bootstrap_vs_R3_palisades": pooled.stratified_bootstrap(
            frames, ["R3_palisades", selected], REPS, seed=1, base="R3_palisades"),
        "probability": {c: probability_metrics(target, c)
                        for c in columns if c != "distance"},
        "runtime_seconds": round(time.time() - started)}
    keep = ["record_id", "issue", *columns]
    target[keep].to_parquet(fire_dir(FIRE) / f"scores_{population}.parquet")
    return result


def main(selected_override: str | None):
    if REPORT.exists():
        raise SystemExit(f"{REPORT} exists: Mountain was already scored once (revision 4).")
    if STARTED.exists():
        raise SystemExit(f"{STARTED} exists: a Mountain run started and did not finish. Record "
                         "what happened in docs/DECISIONS.md before removing the marker.")
    development = json.loads(DEVELOPMENT_REPORT.read_text())
    selected = development["selected_model"]
    if selected_override and selected_override != selected:
        raise SystemExit(f"the development report selected {selected}, not {selected_override}")
    fires = pooled.usable_fires()
    if fires != development["usable_fires"]:
        raise SystemExit(f"usable fires changed since development: {fires}")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).isoformat()
    STARTED.write_text(json.dumps({"started_at_utc": stamp, "selected_model": selected}) + "\n")

    report = {"fire": FIRE, "name": REGISTRY[FIRE].name, "role": "test (scored once)",
              "protocol": "revision 4", "scored_at_utc": stamp, "selected_model": selected,
              "selection": development["selection_rule"],
              "development_fires": development["fires"],
              "primary": f"{selected} minus distance, mean ROC-AUC over eligible issue times, "
                         "regional population, 1,000 block resamples; supported if the 95% "
                         "interval is above 0",
              "labels": pooled.LABELS, "populations": {}}
    for population in ("regional", "inspected"):
        result = score_population(population, fires, selected)
        report["populations"][population] = result
        for column in [selected, "R3_palisades", "distance"]:
            m = result["metrics"].get(column, {})
            print(population, f"{column:14s} macro AUC {m.get('macro_roc_auc', float('nan')):.4f}"
                              f"  R@10 {m.get('macro_recall_at_10pct', float('nan')):.3f}",
                  flush=True)

    regional = report["populations"]["regional"]
    models = regional["metrics"]
    interval = regional["bootstrap_vs_distance"][f"{selected}_minus_distance"]["ci95"]
    difference = models[selected]["macro_roc_auc"] - models["distance"]["macro_roc_auc"]
    report["primary_result"] = {"difference": difference, "ci95": interval,
                                "supported": bool(interval[0] > 0)}
    secondary = regional["bootstrap_vs_R3_palisades"][f"{selected}_minus_R3_palisades"]["ci95"]
    report["secondary_vs_R3_palisades"] = {
        "difference": models[selected]["macro_roc_auc"] - models["R3_palisades"]["macro_roc_auc"],
        "ci95": secondary}
    REPORT.write_text(json.dumps(report, indent=1, default=str) + "\n")
    STARTED.unlink()
    print(json.dumps({"primary_result": report["primary_result"],
                      "secondary_vs_R3_palisades": report["secondary_vs_R3_palisades"]}, indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--selected", choices=pooled.CANDIDATES, default=None,
                        help="optional check that the development report selected this model")
    main(parser.parse_args().selected)
