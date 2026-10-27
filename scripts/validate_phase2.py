"""Read-only checksum, asset and schema validation of a frozen local pilot."""

import argparse
import hashlib
import json
from pathlib import Path

from emberestimate.manifest import canonical_bytes
from emberestimate.provenance import sha256
from emberestimate.schema import validate_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.dataset / "manifest.json").read_text())
    checksum = manifest.pop("checksum")
    if hashlib.sha256(canonical_bytes(manifest)).hexdigest() != checksum:
        raise ValueError("Manifest checksum mismatch")
    if sha256(args.dataset / "records.json") != manifest["records_sha256"]:
        raise ValueError("Record checksum mismatch")
    records = json.loads((args.dataset / "records.json").read_text())
    for row in records:
        for key, field in [("pre", "pre_image_path"), ("post", "post_image_path"),
                           ("mask", "mask_path")]:
            if sha256(args.dataset / row[field]) != row["asset_sha256"][key]:
                raise ValueError("Asset checksum mismatch")
    report = validate_dataset(records, args.dataset)
    failures = [row for row in report if row["errors"]]
    if failures:
        raise ValueError(f"Metadata validation failed: {failures}")
    print(json.dumps({"structural_errors": 0, "records": len(records),
                      "quality_flagged_records": sum(bool(row["quality_issues"]) for row in report),
                      "checksum": checksum, "training_ready": manifest["training_ready"]},
                     indent=2))


if __name__ == "__main__":
    main()
