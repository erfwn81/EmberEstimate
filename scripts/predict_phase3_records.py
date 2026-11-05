"""R5: run a frozen release over every crop of a Phase 3 version; GeoJSON + block summary.

Uses the same frozen crops the model was evaluated on (equivalent to `emberestimate predict`
on the source rasters). Outputs stay local under outputs/phase3/predictions/. Properties are
the record id, DINS label (for comparison), tier, split, structure type and flags; no
address, owner or parcel field exists in the records.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from rasterio.warp import transform_geom
from shapely import from_wkt
from shapely.geometry import mapping

from ember_estimate.data.phase3 import MEAN, STD
from ember_estimate.inference import LOW_CONFIDENCE, Backend
from emberestimate.phase3 import MIN_FOOTPRINT_M2, REVIEW_STRUCTURE_TYPES


def flags_for(record, confidence):
    flags = []
    if confidence < LOW_CONFIDENCE:
        flags.append("low_confidence")
    if record["assoc_status"] in ("missing_footprint", "ms_fallback"):
        flags.append("missing_or_fallback_footprint")
    if (record["structure_type_original"] in REVIEW_STRUCTURE_TYPES
            or record["footprint_area_m2"] < MIN_FOOTPRINT_M2):
        flags.append("accessory_or_small_structure")
    if "large_shift" in record["quality_flags"]:
        flags.append("large_shift")
    if not record["coarse_confident"]:
        flags.append("coarse_unmeasurable_georeference_fallback")
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--variant", default="uniform_naip")
    parser.add_argument("--model", type=Path, default=Path("outputs/release/final_model"))
    parser.add_argument("--extra-model", type=Path,
                        help="optional 3-class release whose probabilities are added")
    parser.add_argument("--out", type=Path, default=Path("outputs/phase3/predictions"))
    parser.add_argument("--batch-size", type=int, default=128)
    args = parser.parse_args()
    records = json.loads((args.dataset / args.variant / "records.json").read_text())
    backends = {"binary": Backend(args.model, "torch", "cuda")}
    if args.extra_model:
        backends["3class"] = Backend(args.extra_model, "torch", "cuda")
    outputs = {name: [] for name in backends}
    for start in range(0, len(records), args.batch_size):
        chunk = records[start:start + args.batch_size]
        arrays = {"pre": [], "post": [], "mask": []}
        for record in chunk:
            with np.load(args.dataset / record["pre_image_path"]) as crop:
                arrays["pre"].append((crop["pre"].astype(np.float32) / 255 - MEAN) / STD)
                arrays["post"].append((crop["post"].astype(np.float32) / 255 - MEAN) / STD)
                arrays["mask"].append(crop["mask"].astype(np.float32))
        stacked = {k: np.stack(v).astype(np.float32) for k, v in arrays.items()}
        for name, backend in backends.items():
            outputs[name].append(backend(stacked["pre"], stacked["post"], stacked["mask"]))
        if start % (args.batch_size * 20) == 0:
            print(f"{start + len(chunk)}/{len(records)}", flush=True)
    probabilities = {name: np.concatenate(v) for name, v in outputs.items()}
    event = args.dataset.name.split("-")[1]
    features, blocks = [], defaultdict(lambda: defaultdict(float))
    for i, record in enumerate(records):
        p = probabilities["binary"][i]
        confidence = float(p.max())
        geometry = transform_geom("EPSG:32611", "EPSG:4326", mapping(from_wkt(
            record["footprint_wkt"])))
        properties = {
            "record_id": record["record_id"], "dins_damage": record["damage_label_original"],
            "tier": record["tier"], "split": record["dataset_split"],
            "block": record["block"], "structure_type": record["structure_type_normalized"],
            "assoc_status": record["assoc_status"], "pre_source": record["pre_source"],
            "post_source": record["post_source"], "p_destroyed": float(p[1]),
            "predicted_class": "destroyed" if p[1] >= 0.5 else "not_destroyed",
            "calibrated_confidence": confidence, "flags": flags_for(record, confidence)}
        if "3class" in probabilities:
            q = probabilities["3class"][i]
            properties["p_3class"] = {"no_damage": float(q[0]), "damaged": float(q[1]),
                                      "destroyed": float(q[2])}
        features.append({"type": "Feature", "id": record["record_id"], "geometry": geometry,
                         "properties": properties})
        block = blocks[record["block"]]
        block["records"] += 1
        if record["tier"] in ("tier_A", "tier_B") and record["y_binary"] is not None:
            block["eligible"] += 1
            block["dins_destroyed"] += record["y_binary"]
            block["predicted_destroyed"] += p[1] >= 0.5
            block["expected_destroyed"] += float(p[1])
    args.out.mkdir(parents=True, exist_ok=True)
    collection = {"type": "FeatureCollection", "features": features, "properties": {
        "event": event, "variant": args.variant, "model": str(args.model),
        "notice": "Research estimate of visible damage. Not an insurance, engineering, "
                  "appraisal or official assessment. Maxar imagery CC BY-NC 4.0."}}
    (args.out / f"{event}_{args.variant}_predictions.geojson").write_text(json.dumps(collection))
    summary = {name: dict(values) for name, values in sorted(blocks.items())}
    totals = {k: float(sum(b.get(k, 0.0) for b in summary.values()))
              for k in ("records", "eligible", "dins_destroyed", "predicted_destroyed",
                        "expected_destroyed")}
    (args.out / f"{event}_{args.variant}_block_summary.json").write_text(json.dumps(
        {"totals": totals, "blocks": summary}, indent=2) + "\n")
    print(event, args.variant, totals)


if __name__ == "__main__":
    main()
