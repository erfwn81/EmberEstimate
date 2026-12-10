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

from emberestimate.active_fire import FIRES, fires_in, raw_dir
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
    # Revision 5 (adaptation 3, amendments 1 and 2): NAIP source tiles flown at or after the
    # ignition are excluded from the mosaic, so their pixels are no data.
    catalog = r4.naip_catalog(bounds)
    if not catalog:
        raise SystemExit(f"{fire}: no NAIP 2024 catalogue items under the homes")
    late = [item for item in catalog if item["flown"] >= FIRES[fire]["ignition"]]
    rule = r4.rule_excluding([item["objectid"] for item in late])
    kept = [item for item in catalog if item not in late]
    flown = sorted({item["flown"].date().isoformat() for item in kept})
    print(fire, "NAIP catalogue", len(catalog), "kept", len(kept), "flown", flown[0], "to",
          flown[-1], "excluded (post-ignition):", [item["name"] for item in late], flush=True)
    # Only the tiles within PAD_M of a building (identical features, far fewer downloads).
    keys = r4.needed_tiles(regional[["x", "y"]].to_numpy(), PAD_M)
    tiles = r4.fetch_naip(bounds, RAW / "naip" / fire, tiles=keys, rule=rule)
    (RAW / f"naip_{fire}_manifest.json").write_text(json.dumps({
        "service": r4.NAIP, "mosaic_rule": rule,
        "excluded_post_ignition": [item["name"] for item in late], "resolution_m": r4.NAIP_RES_M,
        "tile_m": r4.NAIP_TILE_M, "tiles": len(tiles), "bounds_utm11n": bounds,
        "catalog_items": len(catalog), "flown_first": flown[0], "flown_last": flown[-1],
        "retrieved_at_utc": pd.Timestamp.now("UTC").isoformat()}, indent=2) + "\n")
    print(fire, "NAIP tiles", len(tiles), f"{time.monotonic() - started:.0f} s", flush=True)

    veg = r4.vegetation_features_tiled(regional[["x", "y"]].to_numpy(),
                                       dict(zip(keys, tiles, strict=True)))
    veg.insert(0, "record_id", regional["record_id"].to_numpy())
    veg.to_parquet(DATA / f"r4_static_{fire}.parquet")
    print(fire, "F1 homes with a missing ring:", int(veg[r4.VEGETATION_FEATURES].isna()
                                                     .any(axis=1).sum()), flush=True)
    print(fire, "F1 vegetation", veg.shape, f"{time.monotonic() - started:.0f} s", flush=True)

    rows = pd.read_parquet(DATA / f"forecast_rows_regional_{fire}.parquet",
                           columns=["record_id", "issue", "reached"])
    neighbours = r4.neighbour_features(regional, regional, rows)
    print(fire, "F2 neighbours", neighbours.shape, f"{time.monotonic() - started:.0f} s",
          flush=True)
    detections = pd.read_pickle(DATA / f"detections_{fire}.pkl")
    geometry = r4.geometry_features(regional, detections, Winds(raw_dir(fire) / "hrrr"),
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
    parser.add_argument("--fires", nargs="+", choices=list(FIRES), default=fires_in("la2025"))
    for name in parser.parse_args().fires:
        build(name)
