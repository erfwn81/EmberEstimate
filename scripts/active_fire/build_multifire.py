"""Build the revision 4 multi-fire dataset (buildings, detections, forecast rows per fire).

Reads data/active_fire/multi/<fire>/raw (fetch_multifire.py) or, for Palisades and Eaton, the
shared Phase 3/4 inputs. Writes per fire (git-ignored):
  detections_parsed.pkl  every detection in the fire box (cache)
  detections.pkl         detections attributed to the fire (causal clustering)
  buildings.parquet      regional population with ``inspected``, static features, arrival
  rows.parquet           one row per building per hourly issue (revision 3 + 4 features)
  audit.json             counts and timing; no outcome counts for the test fire
and reports/active_fire/multifire_build.json (committed summary).
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from emberestimate.active_fire import detections as det
from emberestimate.active_fire import multifire
from emberestimate.active_fire.fires import REGISTRY, fire_dir, inputs

REPORT = Path("reports/active_fire")
PAD_M = 20_000


def _box(fire: str):
    features = json.loads(inputs(fire)["dins"].read_text())["features"]
    points = np.array([f["geometry"]["coordinates"][:2] for f in features], float)
    (x0, y0), (x1, y1) = points.min(0) - PAD_M, points.max(0) + PAD_M
    return float(x0), float(y0), float(x1), float(y1)


def _parse_goes(args):
    path, box = args
    try:
        return det.goes_detections(path, box)
    except Exception as error:  # a corrupt or empty file must not stop the build
        print("skip", path.name, error, flush=True)
        return []


def _parse_viirs(args):
    path, box = args
    try:
        return det.viirs_detections(path, box)
    except Exception as error:
        print("skip", path.name, error, flush=True)
        return []


def parsed_detections(fire: str, workers: int) -> pd.DataFrame:
    cache = fire_dir(fire) / "detections_parsed.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    shared = Path("data/active_fire/detections_all.pkl")
    if REGISTRY[fire].shared_inputs and shared.exists():
        return pd.read_pickle(shared)  # the revision 3 parse of the same files (both fires)
    box, paths = _box(fire), inputs(fire)
    goes = sorted(paths["goes"].glob("*.nc"))
    viirs = sorted(paths["viirs"].glob("*.nc")) if paths["viirs"].exists() else []
    if REGISTRY[fire].shared_inputs:  # shared directory spans both January 2025 fires
        start = REGISTRY[fire].discovered - pd.Timedelta(hours=1)
        end = REGISTRY[fire].discovered + pd.Timedelta(hours=40)

        def within(p, calendar):
            t = det.file_times(p.name, calendar=calendar)["start"]
            return start - pd.Timedelta(hours=10) <= t <= end
        goes = [p for p in goes if within(p, False)]
        viirs = [p for p in viirs if within(p, True)]
    rows = []
    with ProcessPoolExecutor(workers) as pool:
        for part in pool.map(_parse_goes, [(p, box) for p in goes], chunksize=8):
            rows += part
        for part in pool.map(_parse_viirs, [(p, box) for p in viirs]):
            rows += part
    frame = pd.DataFrame(rows)
    for column in ("observed", "available"):
        frame[column] = pd.to_datetime(frame[column], utc=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    frame.to_pickle(cache)
    return frame


def ready(fire: str) -> bool:
    paths = inputs(fire)
    hrrr = paths["hrrr"]
    return (paths["dins"].exists() and paths["footprints"].exists() and paths["dem"].exists()
            and paths["fuel"].exists() and paths["goes"].exists()
            and hrrr.exists() and any(hrrr.glob("*.npz"))
            and (REGISTRY[fire].shared_inputs
                 or (fire_dir(fire) / "raw" / "manifest_hrrr.json").exists()))


def main(fires: list[str], workers: int, force: bool):
    REPORT.mkdir(parents=True, exist_ok=True)
    report_path = REPORT / "multifire_build.json"
    report = json.loads(report_path.read_text()) if report_path.exists() else {"fires": {}}
    for fire in fires:
        if REGISTRY[fire].role == "excluded":
            continue
        if not ready(fire):
            print(fire, "inputs not ready; skipped", flush=True)
            continue
        if (fire_dir(fire) / "audit.json").exists() and not force:
            report["fires"][fire] = json.loads((fire_dir(fire) / "audit.json").read_text())
            continue
        frame = parsed_detections(fire, workers)
        summary = multifire.build_fire(fire, frame)
        report["fires"][fire] = summary
        print(fire, {k: summary[k] for k in ("residential_inspected", "uninspected_added",
                                             "eligible_fire", "detections_attributed")},
              flush=True)
        report_path.write_text(json.dumps(report, indent=1, default=str) + "\n")
    report_path.write_text(json.dumps(report, indent=1, default=str) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fires", nargs="*", default=list(REGISTRY))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    arguments = parser.parse_args()
    main(arguments.fires, arguments.workers, arguments.force)
