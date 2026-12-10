"""Build the forecast dataset for one study area (Stage 1 inputs and Stage 2 timing audit).

Outputs (git-ignored) under data/active_fire/:
  detections_all.pkl, detections_<fire>.pkl   time-stamped detections (attributed per fire)
  buildings_<fire>.parquet                     residential DINS records + static features
  forecast_rows_<fire>.parquet                 one row per building per issue time
Report (committed): reports/active_fire/stage2_timing_audit.json. Outcome counts are only
computed for the development fire: Eaton (revision 3) and Park (revision 5) are test fires.

    PYTHONPATH=src python scripts/active_fire/build_dataset.py [--population regional]
        [--area park2024]

The default area is Los Angeles 2025 (Palisades and Eaton), with the original file names.
For another area the detection cache and audit carry the area name.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import AREAS, FIRES, dataset, detections, fires_in

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire")
# Detection boxes in UTM 11N (protocol revision 5 keeps UTM 11N for Park as well).
BOXES = {"la2025": (340000, 3760000, 412000, 3795000),  # both LA fires with margin
         "park2024": (45000, 4390000, 142000, 4510000)}  # Park DINS extent + ~25 km


def parse_detections(area: str = "la2025") -> pd.DataFrame:
    raw, rows = AREAS[area]["raw"], []
    for path in sorted((raw / "viirs_efire").glob("*.nc")):
        rows += detections.viirs_detections(path, BOXES[area])
    for path in sorted((raw / "goes18_fdcc").glob("*.nc")):
        rows += detections.goes_detections(path, BOXES[area])
    frame = pd.DataFrame(rows)
    for column in ("observed", "available"):
        frame[column] = pd.to_datetime(frame[column], utc=True)
    frame.to_pickle(DATA / AREAS[area]["detections"])
    return frame


def main(population: str = "dins", area: str = "la2025"):
    DATA.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    suffix = "" if population == "dins" else f"_{population}"
    raw = AREAS[area]["raw"]
    cached = DATA / AREAS[area]["detections"]
    everything = pd.read_pickle(cached) if population != "dins" and cached.exists() \
        else parse_detections(area)
    winds = dataset.Winds(raw / "hrrr")
    audit = {"detections_parsed": {s: int(n) for s, n in everything["source"].value_counts()
                                   .items()}, "fires": {}}
    for fire in fires_in(area):
        fire_detections = dataset.attribute_detections(everything, fire)
        fire_detections.to_pickle(DATA / f"detections_{fire}.pkl")
        buildings = dataset.load_buildings(fire) if population == "dins" else \
            dataset.load_regional(fire, raw / f"footprints_usa_{fire}.json")
        buildings = dataset.static_features(
            buildings, raw / f"footprints_usa_{fire}.json", raw / f"dem10m_{fire}.tif",
            raw / f"landfire_fbfm40_{fire}.tif")
        buildings["arrival_observed"] = dataset.arrival_times(buildings, fire_detections)
        buildings.to_parquet(DATA / f"buildings{suffix}_{fire}.parquet")
        frames, per_issue = [], []
        for issue in dataset.issue_times(fire):
            if not (fire_detections["available"] <= issue).any():
                continue
            rows = dataset.dynamic_features(buildings, fire_detections, winds, issue, fire)
            frames.append(rows)
            known = fire_detections[fire_detections["available"] <= issue]
            entry = {"issue_utc": issue.isoformat(), "hrrr_init": str(rows["hrrr_init"].iloc[0]),
                     "detections_known": int(len(known)),
                     "viirs_known": int((known["source"] != "goes18").sum()),
                     "buildings": int(len(rows)), "reached": int(rows["reached"].sum()),
                     "at_risk": int((~rows["reached"]).sum())}
            if FIRES[fire]["role"] == "development":
                at_risk = ~rows["reached"].to_numpy()
                entry["at_risk_destroyed"] = int(buildings["destroyed"].to_numpy()[at_risk].sum())
            per_issue.append(entry)
        table = pd.concat(frames, ignore_index=True)
        table.to_parquet(DATA / f"forecast_rows{suffix}_{fire}.parquet")
        first = fire_detections.sort_values("available").iloc[0]
        audit["fires"][fire] = {
            "role": FIRES[fire]["role"], "ignition_utc": FIRES[fire]["ignition"].isoformat(),
            "residential_buildings": int(len(buildings)),
            "uninspected_added": int((~buildings.get("inspected", pd.Series(True,
                                       index=buildings.index)).astype(bool)).sum()),
            "detections_attributed": {s: int(n) for s, n in
                                      fire_detections["source"].value_counts().items()},
            "first_detection": {"source": first["source"],
                                "observed": first["observed"].isoformat(),
                                "available": first["available"].isoformat()},
            "goes_latency_minutes_median": float(
                (fire_detections.loc[fire_detections["source"] == "goes18", "available"]
                 - fire_detections.loc[fire_detections["source"] == "goes18", "observed"])
                .dt.total_seconds().median() / 60),
            "viirs_latency_minutes_median": float(
                (fire_detections.loc[fire_detections["source"] != "goes18", "available"]
                 - fire_detections.loc[fire_detections["source"] != "goes18", "observed"])
                .dt.total_seconds().median() / 60),
            "never_inside_detected_area": int(np.isnat(
                buildings["arrival_observed"].to_numpy()).sum()),
            "issues": per_issue}
        print(fire, len(buildings), len(table), audit["fires"][fire]["detections_attributed"])
    if "palisades" in audit["fires"]:
        usable = [e for e in audit["fires"]["palisades"]["issues"]
                  if e["at_risk_destroyed"] >= 50]
        audit["stage2_gate"] = {
            "rule": ">= 2 Palisades issue times with >= 50 later-destroyed at-risk buildings",
            "issue_times_meeting_rule": len(usable), "passed": len(usable) >= 2}
    audit["population"] = population
    audit["area"] = area
    name = f"stage2_timing_audit{suffix}" + ("" if area == "la2025" else f"_{area}")
    (REPORT / f"{name}.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit.get("stage2_gate"), indent=2))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--population", choices=["dins", "regional"], default="dins")
    parser.add_argument("--area", choices=list(AREAS), default="la2025")
    arguments = parser.parse_args()
    main(arguments.population, arguments.area)
