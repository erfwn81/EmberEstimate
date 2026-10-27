"""Phase 1 local feasibility gallery; never a training dataset or automatic label adjudicator.

Requires small, address-free ArcGIS queries and Maxar STAC items in data/metadata.
Reads remote COG windows only. Maximum full imagery size is checked before remote access.
"""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.windows import from_bounds
from shapely.geometry import Point, Polygon


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_snapshot(path):
    provenance = load(path.with_name(path.name + ".provenance.json"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != provenance["sha256"]:
        raise ValueError(f"Metadata hash mismatch: {path}")
    return load(path)


def unique_matches(labels, footprints):
    """Accept only one point inside one footprint; preserve all rejected cases for review."""
    if any(len(f["geometry"]["rings"]) != 1 for f in footprints):
        raise ValueError("Complex footprints need explicit multipart/hole review")
    polygons = [Polygon(f["geometry"]["rings"][0]) for f in footprints]
    if any(not polygon.is_valid or polygon.is_empty for polygon in polygons):
        raise ValueError("Invalid footprint geometry requires review")
    candidates = []
    for label in labels:
        point = Point(label["geometry"]["x"], label["geometry"]["y"])
        hits = [i for i, polygon in enumerate(polygons) if polygon.contains(point)]
        candidates.append(hits)
    multiplicity = {}
    for hits in candidates:
        for hit in hits:
            multiplicity[hit] = multiplicity.get(hit, 0) + 1
    matched, rejected = [], []
    for label, hits in zip(labels, candidates, strict=True):
        if len(hits) == 1 and multiplicity[hits[0]] == 1:
            matched.append((label, footprints[hits[0]], polygons[hits[0]]))
        else:
            rejected.append({"inspection_id": label["attributes"]["OBJECTID"],
                             "candidate_count": len(hits),
                             "reason": "missing, ambiguous or shared footprint"})
    return matched, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, default=Path("data/metadata"))
    parser.add_argument("--output", type=Path, default=Path("outputs/pilot"))
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--offset", type=int, default=0, help="Skip earlier candidate matches")
    args = parser.parse_args()
    if not 1 <= args.count <= 20:
        parser.error("Phase 1 supports 1–20 examples only")
    if args.offset < 0:
        parser.error("Offset must be nonnegative")
    if args.output.exists():
        parser.error("Choose a new output directory to preserve evidence")
    labels = load_snapshot(args.metadata / "dins_eaton_pilot.json")
    footprints = load_snapshot(args.metadata / "usa_pilot.json")
    for source in (labels, footprints):
        if source.get("exceededTransferLimit"):
            raise ValueError("Truncated spatial query: reduce pilot extent before matching")
        if source.get("spatialReference", {}).get("wkid") != 32611:
            raise ValueError("Pilot records must use EPSG:32611")
    matches, rejected = unique_matches(labels["features"], footprints["features"])
    pairs = []
    for phase in ("pre", "post"):
        path = args.metadata / f"maxar_{phase}_full.json"
        item = load_snapshot(path)
        provenance = load(path.with_name(path.name + ".provenance.json"))
        url = urljoin(provenance["resolved_url"], item["assets"]["visual"]["href"])
        with urlopen(Request(url, method="HEAD"), timeout=30) as response:
            length = int(response.headers["Content-Length"])
            if response.headers.get("Accept-Ranges") != "bytes":
                raise ValueError("Imagery service must support byte ranges")
        pairs.append((phase, item, url, length))
    if sum(pair[3] for pair in pairs) > 250_000_000:
        raise ValueError("Pilot imagery exceeds the 250 MB full-object budget")
    args.output.mkdir(parents=True)
    manifest = []
    # Fixed common UTM grid allows inspection; registration accuracy remains unmeasured.
    selected = matches[args.offset:args.offset + args.count]
    for index, (label, footprint, polygon) in enumerate(selected, start=args.offset + 1):
        record = {
            "example_id": f"eaton-pilot-{index:02d}", "fire_id": "eaton_2025",
            "inspection_id": label["attributes"]["OBJECTID"],
            "footprint_id": footprint["attributes"]["BUILD_ID"],
            "damage_label_original": label["attributes"]["DAMAGE"],
            "structure_type": label["attributes"]["STRUCTURETYPE"],
            "footprint_occupancy": footprint["attributes"]["PRIM_OCC"],
            "crs": "EPSG:32611", "match_method": "unique_point_in_polygon",
            "review_status": "pending_visual_review", "split": "unassigned",
            "alignment_quality": "common_grid_only_not_measured",
            "quality_flags": ["registration_unmeasured", "inspection_terms_unresolved",
                              "noncommercial_imagery", "early_post_fire_capture"],
        }
        center = polygon.centroid
        radius = max(24, (polygon.bounds[2] - polygon.bounds[0]) / 2 + 8,
                     (polygon.bounds[3] - polygon.bounds[1]) / 2 + 8)
        bounds = (center.x - radius, center.y - radius, center.x + radius, center.y + radius)
        canvas = Image.new("RGB", (640, 382), "#ffffff")
        draw = ImageDraw.Draw(canvas)
        title = f"{record['example_id']} | {record['damage_label_original']}"
        draw.text((8, 8), title, fill="black")
        draw.text((8, 25), record["structure_type"], fill="black")
        for col, (phase, item, url, length) in enumerate(pairs):
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                              CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                              GDAL_HTTP_TIMEOUT="45"):
                with rasterio.open(url) as source:
                    if source.crs.to_epsg() != 32611:
                        raise ValueError("Unexpected raster CRS")
                    window = from_bounds(*bounds, transform=source.transform)
                    data = source.read([1, 2, 3], window=window, out_shape=(3, 320, 320))
                    mask = source.dataset_mask(window=window, out_shape=(320, 320))
            if data.dtype != np.uint8 or mask.min() == 0:
                record["quality_flags"].append(f"{phase}_nodata_or_unexpected_dtype")
            crop = Image.fromarray(np.moveaxis(data, 0, -1).astype(np.uint8))
            overlay = ImageDraw.Draw(crop)
            outline = [((x - bounds[0]) / (2 * radius) * 320,
                        (bounds[3] - y) / (2 * radius) * 320) for x, y in polygon.exterior.coords]
            overlay.line(outline, fill="#00ffff", width=2)
            point = label["geometry"]
            px = (point["x"] - bounds[0]) / (2 * radius) * 320
            py = (bounds[3] - point["y"]) / (2 * radius) * 320
            overlay.ellipse((px - 3, py - 3, px + 3, py + 3), fill="#ff00ff")
            canvas.paste(crop, (col * 320, 62))
            draw.text((col * 320 + 8, 45), f"{phase}: {item['properties']['datetime'][:10]}",
                      fill="black")
            record[phase] = {"url": url, "capture_date": item["properties"]["datetime"],
                             "sensor_gsd_m": item["properties"]["gsd"],
                             "output_pixel_size_m": 0.30517578125,
                             "full_object_bytes": length}
        destination = args.output / f"{record['example_id']}.png"
        canvas.save(destination)
        record["gallery_sha256"] = hashlib.sha256(destination.read_bytes()).hexdigest()
        manifest.append(record)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    report = {"label_count": len(labels["features"]),
              "footprint_count": len(footprints["features"]), "unique_matches": len(matches),
              "gallery_examples": len(manifest), "rejected": rejected,
              "warning": "Spatial candidates only. Manual visual review required. No training."}
    (args.output / "qc.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
