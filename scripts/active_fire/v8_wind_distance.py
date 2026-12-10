"""Revision 8 pilot 2 (exploratory, development fires): wind-stretched distance.

An unfitted ranking from the fire-spread ellipse: a home at distance d from the known fire,
at angle theta from the wind at the nearest front point, is ranked by
d (1 - e cos theta) / (1 - e), the time to reach it at the ellipse's rate of spread in that
direction relative to the head. The eccentricity e follows the wind through Anderson's (1983)
length-to-breadth ratio (midflame wind taken as 0.4 x the 10 m wind; ratio capped at 3 or 8),
or is fixed (0.5, 0.8, 0.95). Each is also averaged with the revision 7 model's
leave-one-fire-out scores saved by v8_pilot.py (within-issue percentiles; 1:1 and 2:1).

Writes reports/active_fire/v8_wind_distance_<population>.json and prints per-fire tables.
Usage (after v8_pilot.py): PYTHONPATH=src python scripts/active_fire/v8_wind_distance.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import pooled, v7, v8
from emberestimate.active_fire.fires import MULTI

REPORT = Path("reports/active_fire")
BIG = ["woolsey", "palisades", "eaton", "camp"]


def eccentricity(u10, cap: float) -> np.ndarray:
    mph = 0.4 * np.asarray(u10, float) * 2.237
    ratio = 0.936 * np.exp(0.2566 * mph) + 0.461 * np.exp(-0.1548 * mph) - 0.397
    ratio = np.clip(ratio, 1.0, cap)
    return np.sqrt(1 - 1 / ratio ** 2)


def stretched(frame: pd.DataFrame, e) -> np.ndarray:
    d = frame["d_known_m"].to_numpy(float)
    e = np.broadcast_to(np.asarray(e, float), d.shape)
    return -(d * (1 - e * frame["downwind_cos"].to_numpy(float)) / (1 - e))


def main(population: str):
    rows = []
    for fire in v8.development_fires():
        frame = pooled.load_rows(fire, population)
        if not len(frame):
            continue
        saved = pd.read_parquet(MULTI / "v8_pilot" / f"{fire}_{population}.parquet",
                                columns=["record_id", "issue", "W0_V4", "W2_V7"])
        frame = frame.merge(saved, on=["record_id", "issue"], how="inner",
                            validate="one_to_one")
        wind = frame["wind_speed_front"]
        for name, e in [("ell_wind3", eccentricity(wind, 3.0)),
                        ("ell_wind8", eccentricity(wind, 8.0)),
                        ("ell_e50", 0.5), ("ell_e80", 0.8), ("ell_e95", 0.95)]:
            frame[name] = stretched(frame, e)
        model, ell = v7.issue_rank(frame, "W2_V7"), v7.issue_rank(frame, "ell_wind3")
        frame["W2_V7+ell"] = (model + ell) / 2
        frame["W2_V7+ell_2:1"] = (2 * model + ell) / 3
        frame["W2_V7+dist"] = (model + v7.issue_rank(frame, "distance")) / 2
        columns = ["distance", "ell_wind3", "ell_wind8", "ell_e50", "ell_e80", "ell_e95",
                   "W0_V4", "W2_V7", "W2_V7+ell", "W2_V7+ell_2:1", "W2_V7+dist"]
        metrics = pooled.fire_metrics(frame, columns)
        if not metrics["eligible_issues"]:
            continue
        for column in columns:
            extra = v7.extra_metrics(frame, column)
            rows.append({"fire": fire, "ranking": column,
                         "auc": metrics[column]["macro_roc_auc"],
                         "weighted": extra["destruction_weighted_auc"],
                         "early": extra["early_auc"]})
        print(fire, flush=True)
    table = pd.DataFrame(rows)
    out = {"status": "exploratory pilot on development fires; no revision 8 registered",
           "population": population, "metrics": {}}
    pd.set_option("display.width", 220)
    for metric in ("weighted", "auc", "early"):
        pivot = table.pivot(index="ranking", columns="fire", values=metric)
        pivot["MEAN"] = pivot.mean(axis=1)
        pivot["BIG4"] = pivot[BIG].mean(axis=1)
        out["metrics"][metric] = pivot.round(4).to_dict(orient="index")
        print(f"\n{metric}\n{pivot.round(3).to_string()}")
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"v8_wind_distance_{population}.json").write_text(json.dumps(out, indent=1)
                                                                + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--population", choices=["regional", "inspected"], default="regional")
    main(parser.parse_args().population)
