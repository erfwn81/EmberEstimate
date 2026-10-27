"""Create numbered review/contact sheets and matched-building source comparisons locally."""

import argparse
import json
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from shapely import from_wkt

from emberestimate.raster import read_grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", type=Path, default=Path("outputs/phase2/review"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh review output directory")
    args.output.mkdir(parents=True)
    rows = json.loads((args.candidate / "records.json").read_text())
    # Deliberate case review across original types/classes, not balancing the dataset.
    selected = []
    palisades = [row for row in rows if row["fire_id"] == "palisades_2025"]
    for label in ["minor", "affected", "destroyed", "no_visible_damage"]:
        selected += [row for row in palisades if row["damage_label_normalized"] == label][:3]
    for category in ["public_institutional", "accessory"]:
        selected += [row for row in palisades if row["structure_type_normalized"] == category][:2]
    selected = list({row["record_id"]: row for row in selected}.values())
    index = []
    for number, row in enumerate(selected, 1):
        key = f"P{number:02d}"
        image = Image.open(args.candidate / "gallery" / (row["record_id"] + ".png"))
        ImageDraw.Draw(image).text((6, 57), key, fill="black")
        image.save(args.output / (key + ".png"))
        index.append({"example": key, "record_id": row["record_id"],
                      "label": row["damage_label_original"], "type": row["structure_type_original"],
                      "association": row["association_status"],
                      "alignment": row["alignment_status"]})
    for start in range(0, len(index), 4):
        canvas = Image.new("RGB", (1920, 780), "white")
        for j, row in enumerate(index[start:start + 4]):
            canvas.paste(Image.open(args.output / (row["example"] + ".png")),
                         ((j % 2) * 960, (j // 2) * 390))
        canvas.save(args.output / f"palisades-contact-{start // 4 + 1}.png")
    (args.output / "review-index.json").write_text(json.dumps(index, indent=2) + "\n")
    compare = []
    for event in ["eaton", "palisades"]:
        options = [row for row in rows if row["fire_id"] == event + "_2025"
                   and row["footprint_wkt"]]
        for category in ["destroyed", "no_visible_damage", "affected", "minor"]:
            matching = [row for row in options if row["damage_label_normalized"] == category]
            if matching:
                compare.append(matching[0])
    for i, row in enumerate(compare, 1):
        event = row["fire_id"].split("_")[0]
        polygon = from_wkt(row["footprint_wkt"])
        center = polygon.centroid
        bounds = (center.x - 32, center.y - 32, center.x + 32, center.y + 32)
        canvas = Image.new("RGB", (1280, 360), "white")
        draw = ImageDraw.Draw(canvas)
        files = ["maxar_pre", "naip_pre", "maxar_post", "noaa_post"]
        for col, source in enumerate(files):
            path = Path("data/phase2/regions") / event / (source + ".tif")
            draw.text((col * 320 + 5, 5), source, fill="black")
            if path.exists():
                with rasterio.open(path) as image:
                    data, _, _ = read_grid(image, bounds, 0.6)
                canvas.paste(Image.fromarray(np.moveaxis(data, 0, -1)).resize((320, 320)),
                             (col * 320, 40))
            else:
                draw.text((col * 320 + 5, 80), "No verified pre-fire Maxar coverage", fill="black")
        draw.text((5, 23), event + " | " + row["damage_label_original"] +
                  " | common 0.6 m grid, no inter-source correction", fill="black")
        canvas.save(args.output / f"comparison-{i:02d}.png")
    print(json.dumps(index, indent=2))


if __name__ == "__main__":
    main()
