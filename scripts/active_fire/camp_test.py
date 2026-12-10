"""Protocol revision 7 primary test: score the Camp fire once.

Refits the revision 7 model fixed at registration (emberestimate.active_fire.v7) and the
revision 4 final model (V4_ensemble, revision 4 weights) on every revision 7 development fire,
fits the revision 3 model on Palisades alone, and scores Camp in the regional (primary) and
inspected (secondary) populations.

A lock (reports/active_fire/camp_test.json) prevents a second scoring; a marker written before
any Camp row is read (camp_test.started) makes an interrupted run visible. Writes the report
and data/active_fire/multi/camp/scores_v7_<population>.parquet (git-ignored).
"""

import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import pooled, v7
from emberestimate.active_fire.fires import REGISTRY, fire_dir

FIRE = "camp"
REPORT = Path("reports/active_fire/camp_test.json")
STARTED = REPORT.with_suffix(".started")
DEVELOPMENT_REPORT = Path("reports/active_fire/v7_development_regional.json")
REPS = 1000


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


def score_population(population: str, fires: list[str]) -> dict:
    started = time.time()
    frames = {}
    for fire in fires:
        frame = pooled.load_rows(fire, population)
        if len(frame):
            frames[fire] = v7.add_relative(frame)
    developed = json.loads(Path(f"reports/active_fire/v7_development_{population}.json")
                           .read_text())["fires"]
    if list(frames) != developed:  # checked before any Camp row is read
        STARTED.unlink()
        raise SystemExit(f"{population}: training fires {list(frames)} differ from the "
                         f"development fires {developed}")
    pool = v7.Pool(frames)
    palisades = frames["palisades"]
    train_summary = {"fires": list(frames), "at_risk_rows_per_fire": pool.sizes,
                     "palisades_rows_for_R3": int(len(palisades))}
    old = pool.rows(list(frames), "rev4")
    new = pool.rows(list(frames), v7.SCHEME)
    r3 = pooled.fit("R3_palisades", palisades.assign(weight=1.0))
    del frames, palisades

    target = v7.add_relative(pooled.load_rows(FIRE, population))
    target["V4_ensemble"] = pooled.score_all(old, target,
                                             ["V4_logistic", "V4_hgb"])["V4_ensemble"]
    for name, values in v7.score_final(new, target).items():
        target[name] = values
    target["R3_palisades"] = r3.predict(target)
    del old, new
    columns = [v7.FINAL, *v7.MEMBERS, "V4_ensemble", "R3_palisades", "distance"]
    metrics = pooled.fire_metrics(target, columns)
    for column in columns:
        if column in metrics:
            metrics[column].update(v7.extra_metrics(target, column))
    frames = {FIRE: target}
    result = {
        "population": population, "train": train_summary, "metrics": metrics,
        "bootstrap_vs_V4_ensemble": pooled.stratified_bootstrap(
            frames, ["V4_ensemble", v7.FINAL], REPS, seed=0, base="V4_ensemble"),
        "bootstrap_vs_distance": pooled.stratified_bootstrap(
            frames, ["distance", v7.FINAL, "V4_ensemble", "R3_palisades"], REPS, seed=1,
            base="distance"),
        "probability": {c: probability_metrics(target, c)
                        for c in columns if c != "distance"},
        "runtime_seconds": round(time.time() - started)}
    target[["record_id", "issue", *columns]].to_parquet(
        fire_dir(FIRE) / f"scores_v7_{population}.parquet")
    return result


def main():
    if REPORT.exists():
        raise SystemExit(f"{REPORT} exists: Camp was already scored once (revision 7).")
    if STARTED.exists():
        raise SystemExit(f"{STARTED} exists: a Camp run started and did not finish. Record "
                         "what happened in docs/DECISIONS.md before removing the marker.")
    development = json.loads(DEVELOPMENT_REPORT.read_text())
    fires = v7.development_fires()
    members = {k: list(v) for k, v in v7.MEMBERS.items()}
    if development["final_model"] != v7.FINAL or development["members"] != members:
        raise SystemExit("the development report does not match the registered model")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).isoformat()
    STARTED.write_text(json.dumps({"started_at_utc": stamp, "final_model": v7.FINAL}) + "\n")

    report = {"fire": FIRE, "name": REGISTRY[FIRE].name, "role": "test (scored once)",
              "protocol": "revision 7", "scored_at_utc": stamp, "final_model": v7.FINAL,
              "members": {k: list(v) for k, v in v7.MEMBERS.items()},
              "development_fires": development["fires"],
              "primary": f"{v7.FINAL} minus V4_ensemble, mean ROC-AUC over eligible issue "
                         "times, regional population, 1,000 block resamples; supported if the "
                         "95% interval is above 0",
              "labels": development["labels"], "populations": {}}
    for population in ("regional", "inspected"):
        result = score_population(population, fires)
        report["populations"][population] = result
        for column in [v7.FINAL, "V4_ensemble", "R3_palisades", "distance"]:
            m = result["metrics"].get(column, {})
            print(population, f"{column:13s} macro AUC {m.get('macro_roc_auc', float('nan')):.4f}"
                              f"  R@10 {m.get('macro_recall_at_10pct', float('nan')):.3f}",
                  flush=True)

    regional = report["populations"]["regional"]
    models = regional["metrics"]

    def difference(base: str, boot: str) -> dict:
        interval = regional[boot][f"{v7.FINAL}_minus_{base}"]["ci95"]
        return {"difference": models[v7.FINAL]["macro_roc_auc"]
                - models[base]["macro_roc_auc"], "ci95": interval,
                "supported": bool(interval[0] > 0)}

    report["primary_result"] = difference("V4_ensemble", "bootstrap_vs_V4_ensemble")
    report["secondary_vs_distance"] = difference("distance", "bootstrap_vs_distance")
    REPORT.write_text(json.dumps(report, indent=1, default=str) + "\n")
    STARTED.unlink()
    print(json.dumps({"primary_result": report["primary_result"],
                      "secondary_vs_distance": report["secondary_vs_distance"]}, indent=1))


if __name__ == "__main__":
    main()
