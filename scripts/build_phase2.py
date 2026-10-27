"""Build a local QC dataset candidate and galleries. Does not train or publish data."""

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import rasterio
from phase2_sources import EVENTS, region_bounds
from PIL import Image, ImageDraw
from shapely.geometry import Point

from emberestimate.association import associate, structure_type
from emberestimate.auxiliary import nasa_features
from emberestimate.provenance import load_snapshot, sha256
from emberestimate.raster import building_mask, cut, quality, read_grid, registered_crop, write_rgb
from emberestimate.registration import (
    correct_translation,
    local_measurement,
    measure_translation,
    reference_mask,
)
from emberestimate.schema import normalize_damage, validate_dataset

VERSION = "emberestimate-pilot-v0.1"


def gallery(path, record, pre, post, mask):
    canvas = Image.new("RGB", (960, 390), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((6, 4), record["record_id"] + " | " + record["damage_label_original"], fill="black")
    draw.text((6, 19), record["structure_type_original"], fill="black")
    was_corrected = record["registration"]["correction_applied"]
    post_label = "post (corrected)" if was_corrected else "post (original)"
    for i, (data, name) in enumerate([(pre, "pre"), (post, post_label),
                                     (np.repeat(mask[None] * 255, 3, axis=0), "building mask")]):
        image = Image.fromarray(np.moveaxis(data, 0, -1)).resize((320, 320))
        canvas.paste(image, (i * 320, 70))
        draw.text((i * 320 + 6, 44), name, fill="black")
    canvas.save(path)


def registration_figure(path, pre, post, corrected, stable, report):
    tiles = []
    for image, label in [(pre, "pre"), (post, "post original"),
                         (corrected, "post translated"),
                         (np.where(stable[:, :, None], pre, 0), "stable reference mask")]:
        tile = Image.new("RGB", (420, 450), "white")
        tile.paste(Image.fromarray(image).resize((420, 420)), (0, 30))
        ImageDraw.Draw(tile).text((5, 8), label, fill="black")
        tiles.append(tile)
    canvas = Image.new("RGB", (1680, 480), "white")
    for i, tile in enumerate(tiles):
        canvas.paste(tile, (420 * i, 0))
    note = (f"held-out RMS px: {report['before_error_px']} -> {report['alignment_error_px']} | "
            f"status: {report['alignment_status']}")
    ImageDraw.Draw(canvas).text((5, 455), note, fill="black")
    canvas.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/phase2/draft"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh output directory; dataset candidates are immutable")
    args.output.mkdir(parents=True)
    (args.output / "assets").mkdir()
    (args.output / "gallery").mkdir()
    references = json.loads(Path("configs/phase2-reference-masks.json").read_text())
    records, diagnostics, comparisons = [], {}, {}
    for event, config in EVENTS.items():
        labels = load_snapshot(config["labels"])
        footprints = load_snapshot(config["footprints"])
        for source in (labels, footprints):
            if source.get("exceededTransferLimit") or source["spatialReference"]["wkid"] != 32611:
                raise ValueError("Truncated or incompatible source records")
        associations, polygons, invalids = associate(labels["features"], footprints["features"])
        region = Path("data/phase2/regions") / event
        source_info = json.loads((region / "sources.json").read_text())
        bounds, resolution = region_bounds(labels), config["resolution"]
        imagery = {}
        comparisons[event] = {}
        for source in ["maxar_pre", "naip_pre", "maxar_post", "noaa_post"]:
            path = region / (source + ".tif")
            if not path.exists():
                continue
            with rasterio.open(path) as image:
                data, valid, transform = read_grid(image, bounds, resolution)
            imagery[source] = (data, valid)
            comparisons[event][source] = quality(data, valid) | {
                "comparison_grid_m": resolution,
                "laplacian_variance": float(cv2.Laplacian(
                    cv2.cvtColor(np.moveaxis(data, 0, -1), cv2.COLOR_RGB2GRAY), cv2.CV_64F).var()),
                "source": source_info["sources"][source],
            }
        primary_pre = "maxar_pre" if event == "eaton" else "naip_pre"
        pre_data, pre_valid = imagery[primary_pre]
        post_data, post_valid = imagery["maxar_post"]
        pre_hwc, post_hwc = np.moveaxis(pre_data, 0, -1), np.moveaxis(post_data, 0, -1)
        stable = reference_mask(pre_valid.shape, transform, list(polygons.values()),
                                references[event], pre_valid & post_valid)
        regional = measure_translation(pre_hwc, post_hwc, stable, resolution)
        corrected, _ = correct_translation(post_hwc, post_valid, regional)
        registration_figure(args.output / "gallery" / (event + "-registration.png"),
                            pre_hwc, post_hwc, corrected, stable, regional)
        diagnostics[event] = {"regional_registration": regional,
                              "associations": associations, "invalid_footprints": invalids,
                              "input_labels": len(labels["features"]),
                              "input_footprints": len(footprints["features"])}
        # Source-to-source context comparisons use the same stable references, not damage labels.
        comparisons[event]["registration_to_pre"] = {}
        for candidate in ["maxar_post", "noaa_post"]:
            data, valid = imagery[candidate]
            result = measure_translation(pre_hwc, np.moveaxis(data, 0, -1),
                                         stable & valid, resolution)
            comparisons[event]["registration_to_pre"][candidate] = {
                key: value for key, value in result.items() if key != "ties"}
        for label, association in zip(labels["features"], associations, strict=True):
            attrs = label["attributes"]
            token = hashlib.sha256(f"{event}:DINS:{attrs['OBJECTID']}".encode()).hexdigest()[:16]
            identifier = f"{event}-{token}"
            index = association["footprint_index"]
            polygon = polygons.get(index)
            point = Point(label["geometry"]["x"], label["geometry"]["y"])
            center = polygon.centroid if polygon is not None else point
            radius = max(24, max(polygon.bounds[2] - polygon.bounds[0],
                                polygon.bounds[3] - polygon.bounds[1]) / 2 + 8) if polygon else 24
            radius = min(96, radius)
            crop_bounds = (center.x - radius, center.y - radius,
                           center.x + radius, center.y + radius)
            pre, pre_mask, crop_transform = cut(
                pre_data, pre_valid, transform, crop_bounds, resolution)
            center_xy = np.array([~transform @ (center.x, center.y)]).reshape(2)
            registration = local_measurement(regional, center_xy, 120 / resolution, resolution)
            post, corrected_valid, _ = registered_crop(
                post_data, post_valid, transform, crop_bounds, resolution, registration)
            mask = building_mask(polygon, crop_transform, pre_mask.shape) if polygon else np.zeros(
                pre_mask.shape, dtype=np.uint8)
            pre_path, post_path = f"assets/{identifier}-pre.tif", f"assets/{identifier}-post.tif"
            mask_path = f"assets/{identifier}-mask.png"
            write_rgb(args.output / pre_path, pre, pre_mask, crop_transform)
            write_rgb(args.output / post_path, post, corrected_valid, crop_transform)
            Image.fromarray(mask * 255).save(args.output / mask_path)
            foot_attrs = footprints["features"][index]["attributes"] if index is not None else {}
            building_key = foot_attrs.get("BUILD_ID", "unmatched-" + token)
            building_id = hashlib.sha256(f"{event}:{building_key}".encode()).hexdigest()[:20]
            row = {
                "record_id": identifier, "building_id": "ee-" + building_id,
                "fire_id": event + "_2025", "inspection_source_id": attrs["OBJECTID"],
                "structure_type_original": attrs.get("STRUCTURETYPE"),
                "structure_type_normalized": structure_type(attrs.get("STRUCTURETYPE")),
                "damage_label_original": attrs.get("DAMAGE"),
                "damage_label_normalized": normalize_damage(attrs.get("DAMAGE")),
                "pre_image_source": "Maxar Open Data" if event == "eaton" else "USDA NAIP",
                "post_image_source": "Maxar Open Data",
                "pre_capture_date": "2025-01-01" if event == "eaton" else "2024-05-06",
                "post_capture_date": "2025-01-10" if event == "eaton" else "2025-01-14",
                "pre_image_path": pre_path, "post_image_path": post_path, "mask_path": mask_path,
                "footprint_source": "ORNL/FEMA USA Structures", "footprint_area_m2":
                    float(polygon.area) if polygon else None,
                "footprint_wkt": polygon.wkt if polygon else None,
                "crs": "EPSG:32611", "gsd_pre_m": 0.36 if event == "eaton" else 0.6,
                "gsd_post_m": source_info["sources"]["maxar_post"]["sensor_gsd_m"],
                "output_pixel_size_m": resolution, **association,
                "alignment_error_px": registration["alignment_error_px"],
                "alignment_error_m": registration["alignment_error_m"],
                "alignment_status": registration["alignment_status"],
                "registration": registration,
                "quality_flags": [], "review_status": "review",
                "nasa_product": "NASA Disasters 2501_sentinel1_dmg",
                "nasa_source_date": config["nasa_date"],
                "nasa_auxiliary_features": nasa_features(region / "nasa_radar.tif", center),
                "data_license_status": "documented_sources; training_and_redistribution_unresolved",
                "dataset_split": "unassigned", "dataset_version": VERSION,
                "training_eligible": False, "publication_eligible": False,
                "crop_quality": {"pre": quality(pre, pre_mask),
                                 "post": quality(post, corrected_valid)},
                "mask_coverage_fraction": min(
                    1.0, float(mask.sum()) * resolution ** 2 / polygon.area) if polygon else 0.0,
                "asset_sha256": {key: sha256(args.output / relative) for key, relative in
                                  [("pre", pre_path), ("post", post_path), ("mask", mask_path)]},
            }
            # Avoid aliasing the association diagnostic's list while adding validation issues.
            row["review_reason"] = list(row["review_reason"])
            records.append(row)
            gallery(args.output / "gallery" / (identifier + ".png"), row, pre, post, mask)
        print(event, "records built", len(labels["features"]), flush=True)
    validation = validate_dataset(records, args.output)
    for row, report in zip(records, validation, strict=True):
        row["quality_flags"] = report["quality_issues"]
        row["review_reason"] = sorted(set(row["review_reason"] + report["quality_issues"] +
                                          ["visual_review_pending"]))
        if any("all_nodata" in issue or "empty_crop" in issue for issue in row["quality_flags"]):
            row["review_status"] = "rejected"
        if report["errors"]:
            raise ValueError(report)
    (args.output / "records.json").write_text(json.dumps(records, indent=2) + "\n")
    (args.output / "diagnostics.json").write_text(json.dumps(diagnostics, indent=2) + "\n")
    (args.output / "imagery_comparison.json").write_text(json.dumps(comparisons, indent=2) + "\n")
    (args.output / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    print("Candidate ready for visual review:", args.output)


if __name__ == "__main__":
    main()
