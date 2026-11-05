"""Read-only validation of a frozen Phase 3 version: checksums, assets, crops, schema, splits."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from emberestimate.manifest import canonical_bytes
from emberestimate.phase3 import LEAK_DISTANCE_M, TIER_B_MAX_NODATA, assert_no_leakage
from emberestimate.provenance import sha256
from emberestimate.schema import validate_dataset

CROP = (224, 224)


def validate_variant(directory: Path):
    manifest = json.loads((directory / "manifest.json").read_text())
    checksum = manifest.pop("checksum")
    if hashlib.sha256(canonical_bytes(manifest)).hexdigest() != checksum:
        raise ValueError("Manifest checksum mismatch")
    if sha256(directory / "records.json") != manifest["records_sha256"]:
        raise ValueError("Record checksum mismatch")
    records = json.loads((directory / "records.json").read_text())
    root = directory.parent
    over_20 = 0
    for row in records:
        path = root / row["pre_image_path"]
        if not path.exists():
            raise ValueError(f"Missing asset {path}")
        if sha256(path) != row["asset_sha256"]["npz"]:
            raise ValueError(f"Asset checksum mismatch {path}")
        if not path.with_suffix(".json").exists():
            raise ValueError(f"Missing sidecar for {path}")
        with np.load(path) as crop:
            for key, channels in (("pre", 3), ("pre_raw", 3), ("post", 3), ("mask", 1)):
                if crop[key].shape != (channels, *CROP) or crop[key].dtype != np.uint8:
                    raise ValueError(f"Bad {key} array in {path}: {crop[key].shape}")
            for key in ("pre_valid", "post_valid"):
                if crop[key].shape != CROP or not crop[key].any():
                    raise ValueError(f"All-nodata or malformed {key} in {path}")
            nodata = 1 - min(crop["pre_valid"].mean(), crop["post_valid"].mean())
        if abs(nodata - max(row["pre_nodata_fraction"], row["post_nodata_fraction"])) > 1e-6:
            raise ValueError(f"Recorded nodata disagrees with asset {path}")
        over_20 += nodata > TIER_B_MAX_NODATA
        if row["tier"] != "review" and nodata > TIER_B_MAX_NODATA:
            raise ValueError(f"Tiered record exceeds nodata limit {path}")
    report = validate_dataset(records)
    errors = [row for row in report if row["errors"]]
    if errors:
        raise ValueError(f"Schema errors: {errors[:3]}")
    buildings = [(r["inspection_source_id"], *r["inspection_xy_utm"], r["y_binary"])
                 for r in records]
    split = {r["inspection_source_id"]: r["dataset_split"] for r in records}
    cell = {r["inspection_source_id"]: r.get("split_unit_id", r["cell"]) for r in records}
    assert_no_leakage(buildings, split, cell, LEAK_DISTANCE_M)
    return {"records": len(records), "checksum": checksum, "assets_verified": len(records),
            "crops_over_20pct_nodata": int(over_20), "schema_structural_errors": 0,
            "split_leakage": "none (split units disjoint, no cross-split pair within 50 m)"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()
    result = {variant.name: validate_variant(variant)
              for variant in sorted(args.dataset.iterdir()) if (variant / "manifest.json").exists()}
    if not result:
        raise ValueError("No variant manifests found")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
