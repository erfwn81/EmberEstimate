"""Build the protocol revision 4 features for both fires (registered 2026-12-09).

Outputs (git-ignored) under data/active_fire/:
  raw/naip/<fire>/naip2024_<x>_<y>.tif   NAIP 2024 four-band tiles, 1 km, 2.5 m (UTM 11N)
  r4_static_<fire>.parquet               record_id + F1 vegetation (regional set, a superset
                                         of the inspected homes)
  r4_dynamic_<fire>.parquet              record_id, issue + F2 neighbours + F3 geometry

    PYTHONPATH=src python scripts/active_fire/build_r4_features.py [--fires palisades eaton]
"""

import argparse
import json
import time
from pathlib import Path

import pandas as pd

from emberestimate.active_fire import FIRES
from emberestimate.active_fire import features_r4 as r4
from emberestimate.active_fire.dataset import Winds

DATA = Path("data/active_fire")
RAW = DATA / "raw"
PAD_M = 150.0  # NAIP margin beyond the outermost building (the 100 m ring needs 100 m)


def build(fire: str):
    started = time.monotonic()
    regional = pd.read_parquet(DATA / f"buildings_regional_{fire}.parquet",
                               columns=["record_id", "x", "y"])
    bounds = (regional["x"].min() - PAD_M, regional["y"].min() - PAD_M,
              regional["x"].max() + PAD_M, regional["y"].max() + PAD_M)
    tiles = r4.fetch_naip(bounds, RAW / "naip" / fire)
    (RAW / f"naip_{fire}_manifest.json").write_text(json.dumps({
        "service": r4.NAIP, "mosaic_rule": r4.NAIP_RULE, "resolution_m": r4.NAIP_RES_M,
        "tile_m": r4.NAIP_TILE_M, "tiles": len(tiles), "bounds_utm11n": bounds,
        "retrieved_at_utc": pd.Timestamp.now("UTC").isoformat()}, indent=2) + "\n")
    print(fire, "NAIP tiles", len(tiles), f"{time.monotonic() - started:.0f} s", flush=True)

    veg = r4.vegetation_features(regional[["x", "y"]].to_numpy(), tiles)
    veg.insert(0, "record_id", regional["record_id"].to_numpy())
    veg.to_parquet(DATA / f"r4_static_{fire}.parquet")
    print(fire, "F1 vegetation", veg.shape, f"{time.monotonic() - started:.0f} s", flush=True)

    rows = pd.read_parquet(DATA / f"forecast_rows_regional_{fire}.parquet",
                           columns=["record_id", "issue", "reached"])
    neighbours = r4.neighbour_features(regional, regional, rows)
    print(fire, "F2 neighbours", neighbours.shape, f"{time.monotonic() - started:.0f} s",
          flush=True)
    detections = pd.read_pickle(DATA / f"detections_{fire}.pkl")
    geometry = r4.geometry_features(regional, detections, Winds(RAW / "hrrr"),
                                    sorted(rows["issue"].unique()))
    print(fire, "F3 geometry", geometry.shape, f"{time.monotonic() - started:.0f} s", flush=True)
    dynamic = neighbours.merge(geometry, on=["record_id", "issue"], validate="one_to_one")
    for column in r4.NEIGHBOUR_FEATURES + r4.GEOMETRY_FEATURES:
        dynamic[column] = dynamic[column].astype("float32")
    dynamic.to_parquet(DATA / f"r4_dynamic_{fire}.parquet")
    print(fire, "done", dynamic.shape, f"{time.monotonic() - started:.0f} s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fires", nargs="+", choices=list(FIRES), default=list(FIRES))
    for name in parser.parse_args().fires:
        build(name)
