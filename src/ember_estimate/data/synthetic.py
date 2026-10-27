"""Fictional colored shapes for software tests; never wildfire observations."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def generate(output, counts=None, seed=17):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    rng, records = np.random.default_rng(seed), []
    counts = counts or {"train": 40, "validation": 15, "test": 15}
    for split, count in counts.items():
        for index in range(count):
            label = index % 5
            key = f"synthetic-{split}-{index:04d}"
            pre = rng.integers(20, 100, (64, 64, 3), dtype=np.uint8)
            post = pre.copy()
            post[16:48, 16:48] = np.array([35 + label * 40, 220 - label * 35, 70 + label * 20])
            mask = Image.new("L", (64, 64))
            ImageDraw.Draw(mask).rectangle((16, 16, 47, 47), fill=255)
            Image.fromarray(pre).save(output / (key + "-pre.png"))
            Image.fromarray(post).save(output / (key + "-post.png"))
            mask.save(output / (key + "-mask.png"))
            records.append(
                {
                    "record_id": key,
                    "building_id": key,
                    "fire_id": "smoke_" + split,
                    "tile_id": key,
                    "crop_group": key,
                    "dataset_split": split,
                    "pre_image_path": key + "-pre.png",
                    "post_image_path": key + "-post.png",
                    "mask_path": key + "-mask.png",
                    "label_index": label,
                    "label_original": f"fictional_shape_{label}",
                    "taxonomy": "synthetic_shapes_5",
                    "structure_type": "fictional",
                    "review_status": "synthetic",
                    "quality_flags": [],
                    "synthetic": True,
                    "rights_training": "permitted",
                    "context": [],
                    "dataset_version": "synthetic-smoke-v1",
                }
            )
    (output / "records.json").write_text(json.dumps(records, indent=2) + "\n")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/synthetic/smoke-v1"))
    args = parser.parse_args()
    print("Generated fictional software-test records:", len(generate(args.output)))


if __name__ == "__main__":
    main()
