"""Prevent event, building, tile, overlapping-crop and duplicate-pixel leakage."""

import hashlib
from pathlib import Path

from PIL import Image


def image_digest(path):
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        return hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()


def validate_splits(records, root=None):
    seen = {key: {} for key in ("fire_id", "building_id", "tile_id", "crop_group", "digest")}
    boxes = []
    for row in records:
        split = row["dataset_split"]
        if split not in {"train", "validation", "calibration", "test"}:
            raise ValueError("Explicit train/validation/calibration/test split required")
        for key in ("fire_id", "building_id", "tile_id", "crop_group"):
            value = row.get(key)
            if value is None:
                raise ValueError(f"Missing leakage-control field: {key}")
            previous = seen[key].setdefault(value, split)
            if previous != split:
                raise ValueError(f"Cross-split {key}: {value}")
        if root is not None:
            base = Path(root).resolve()
            for field in ("pre_image_path", "post_image_path"):
                path = (base / row[field]).resolve()
                if not path.is_relative_to(base):
                    raise ValueError("Asset escapes dataset directory")
                digest = image_digest(path)
                if seen["digest"].setdefault(digest, split) != split:
                    raise ValueError("Duplicate image pixels/files across splits")
        if row.get("crop_bounds"):
            a, b, c, d = row["crop_bounds"]
            crs = row.get("crop_crs")
            if not crs or a >= c or b >= d:
                raise ValueError("Valid common-CRS crop bounds required")
            for old, old_crs, old_split in boxes:
                x, y, z, w = old
                if old_crs != crs:
                    raise ValueError("Normalize crop bounds to one geographic/projected CRS")
                if old_split != split and old_crs == crs and a < z and c > x and b < w and d > y:
                    raise ValueError("Overlapping crop regions cross splits")
            boxes.append(((a, b, c, d), crs, split))


def assign_events(records, event_splits):
    result = []
    for row in records:
        if row["fire_id"] not in event_splits:
            raise ValueError("Unassigned event")
        result.append(row | {"dataset_split": event_splits[row["fire_id"]]})
    validate_splits(result)
    return result
