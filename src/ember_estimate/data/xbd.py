"""Conservative xBD-format adapter. Generated fixtures do not constitute xBD data."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw
from shapely import wkt

LABELS = {"no-damage": 0, "minor-damage": 1, "major-damage": 2, "destroyed": 3}
WILDFIRES = {"santa-rosa-wildfire", "socal-fire"}


def adapt_pair(pre_path, post_path, pre_labels, post_labels, output, *, event, fixture=False):
    if event not in WILDFIRES:
        raise ValueError("Explicitly verified wildfire event required")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    pre_meta, post_meta = [json.loads(Path(path).read_text()) for path in (pre_labels, post_labels)]
    before = {f["properties"]["uid"]: f for f in pre_meta["features"]["xy"]}
    after = post_meta["features"]["xy"]
    if len(before) != len(pre_meta["features"]["xy"]) or len(
        {f["properties"]["uid"] for f in after}
    ) != len(after):
        raise ValueError("Duplicate xBD building UID")
    pre, post = [Image.open(path).convert("RGB") for path in (pre_path, post_path)]
    if pre.size != post.size:
        raise ValueError("Pair dimensions differ; registration audit required")
    tile = Path(post_path).stem.removesuffix("_post_disaster")
    hashes = {
        Path(path).name: hashlib.sha256(Path(path).read_bytes()).hexdigest()
        for path in (pre_path, post_path, pre_labels, post_labels)
    }
    rows, exclusions = [], []
    for feature in after:
        uid, label = feature["properties"]["uid"], feature["properties"].get("subtype")
        if label not in LABELS or uid not in before:
            exclusions.append({"uid": uid, "reason": "unclassified_or_missing_pre_identity"})
            continue
        geometry = wkt.loads(feature["wkt"])
        pre_geometry = wkt.loads(before[uid]["wkt"])
        if not geometry.is_valid or geometry.is_empty or geometry.geom_type != "Polygon":
            raise ValueError("Invalid xBD pixel polygon")
        if not pre_geometry.is_valid or pre_geometry.is_empty:
            raise ValueError("Invalid pre-event xBD polygon")
        x0, y0, x1, y1 = geometry.union(pre_geometry).bounds
        box = (
            max(0, int(x0) - 8),
            max(0, int(y0) - 8),
            min(pre.width, int(x1) + 9),
            min(pre.height, int(y1) + 9),
        )
        if box[0] >= box[2] or box[1] >= box[3]:
            exclusions.append({"uid": uid, "reason": "polygon_outside_image"})
            continue
        token = hashlib.sha256(f"{event}:{tile}:{uid}".encode()).hexdigest()[:20]
        paths = {kind: token + "-" + kind + ".png" for kind in ("pre", "post", "mask")}
        pre.crop(box).save(output / paths["pre"])
        post.crop(box).save(output / paths["post"])
        mask = Image.new("L", (box[2] - box[0], box[3] - box[1]))
        draw = ImageDraw.Draw(mask)
        draw.polygon([(x - box[0], y - box[1]) for x, y in geometry.exterior.coords], fill=255)
        for ring in geometry.interiors:
            draw.polygon([(x - box[0], y - box[1]) for x, y in ring.coords], fill=0)
        mask.save(output / paths["mask"])
        rows.append(
            {
                "record_id": token,
                "building_id": f"{event}:{uid}",
                "fire_id": event,
                "tile_id": tile,
                "crop_group": tile,
                "dataset_split": "unassigned",
                "pre_image_path": paths["pre"],
                "post_image_path": paths["post"],
                "mask_path": paths["mask"],
                "label_index": LABELS[label],
                "label_original": label,
                "taxonomy": "xbd_JDS4",
                "structure_type": "unknown",
                "review_status": "review",
                "quality_flags": ["registration_identity_pending"],
                "synthetic": fixture,
                "source_sha256": hashes,
                "rights_training": "unresolved",
                "rights_evidence": "https://xview2.org/dataset",
                "context": [],
            }
        )
    (output / "records.json").write_text(json.dumps(rows, indent=2) + "\n")
    (output / "exclusions.json").write_text(json.dumps(exclusions, indent=2) + "\n")
    return rows, exclusions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pre", "post", "pre_labels", "post_labels", "output"):
        parser.add_argument("--" + name.replace("_", "-"), required=True, type=Path)
    parser.add_argument("--event", required=True, choices=sorted(WILDFIRES))
    args = parser.parse_args()
    adapt_pair(
        args.pre, args.post, args.pre_labels, args.post_labels, args.output, event=args.event
    )


if __name__ == "__main__":
    main()
