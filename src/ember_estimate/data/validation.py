"""Enforce the real-data or synthetic-only training gate before loading a model."""

from collections import Counter

from .splits import validate_splits


def validate_training_records(
    records, *, scientific=False, classes=5, root=None, require_development_splits=True
):
    if not records or len({row["record_id"] for row in records}) != len(records):
        raise ValueError("Nonempty unique record IDs required")
    if not records[0].get("taxonomy") or len({row.get("taxonomy") for row in records}) != 1:
        raise ValueError("Cannot silently merge source taxonomies")
    validate_splits(records, root)
    for row in records:
        if not isinstance(row["label_index"], int) or not 0 <= row["label_index"] < classes:
            raise ValueError("Unknown/out-of-range class")
        if scientific:
            if not row.get("crop_bounds") or not row.get("crop_crs"):
                raise ValueError("Scientific data need common-CRS crop extents for overlap checks")
            if row.get("synthetic") or row.get("review_status") != "accepted":
                raise ValueError("Scientific training needs real accepted records")
            if (
                row.get("quality_flags")
                or row.get("rights_training") not in {"permitted", "noncommercial only"}
                or not str(row.get("rights_evidence", "")).startswith("https://")
            ):
                raise ValueError("Scientific QC and documented training rights required")
        elif row.get("synthetic") is not True:
            raise ValueError("Gate D accepts generated synthetic data only")
    for split in ("train", "validation") if require_development_splits else ():
        counts = Counter(row["label_index"] for row in records if row["dataset_split"] == split)
        if len(counts) < 2:
            raise ValueError("At least two supported classes in train and validation required")
        if scientific and (len(counts) != classes or min(counts.values()) < 5):
            raise ValueError("Each declared class needs five eligible development examples")
    return {
        "gate": "real_permitted" if scientific else "D_synthetic_software_only",
        "scientific": scientific,
        "counts": dict(Counter(r["dataset_split"] for r in records)),
    }


def main():
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--scientific", action="store_true")
    parser.add_argument("--classes", type=int, default=5)
    args = parser.parse_args()
    rows = json.loads(args.manifest.read_text())
    print(
        json.dumps(
            validate_training_records(
                rows, scientific=args.scientific, classes=args.classes, root=args.manifest.parent
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
