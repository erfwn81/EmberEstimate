"""Propose stable-ground correspondences for visual audit, never automatic QC acceptance.

The low candidate correlation cutoff is exploratory. Only independently inspected ground
landmarks may be promoted to explicit control points; an image matcher score is insufficient.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import rasterio
from PIL import Image, ImageDraw

from emberestimate.association import esri_polygon
from emberestimate.provenance import sha256
from emberestimate.raster import read_grid
from emberestimate.registration import gray, reference_mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="Fresh local output directory; never used by the dataset builder")
    parser.add_argument("--references", type=Path,
                        default=Path("configs/phase2-control-audit.json"))
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refuse to overwrite an existing control-point audit")
    source = Path("data/phase2/regions/palisades")
    bounds = json.loads((source / "sources.json").read_text())["bounds_utm"]
    with rasterio.open(source / "naip_pre.tif") as image:
        pre, valid, transform = read_grid(image, bounds, 0.6)
    with rasterio.open(source / "maxar_post.tif") as image:
        post, post_valid, _ = read_grid(image, bounds, 0.6)
    footprint_path = Path("data/phase2/sources/palisades_central_footprints.json")
    raw = json.loads(footprint_path.read_text())
    polygons = [esri_polygon(feature["geometry"]) for feature in raw["features"]]
    spec = json.loads(args.references.read_text())["palisades"]
    mask = reference_mask(valid.shape, transform, polygons, spec, valid & post_valid)
    a, b = gray(np.moveaxis(pre, 0, -1)), gray(np.moveaxis(post, 0, -1))
    cv2.setNumThreads(1)
    cv2.setRNGSeed(0)
    # Local contrast removes broad illumination differences but preserves geometry.
    def normalize(image):
        values = image.astype(np.float32)
        mean = cv2.GaussianBlur(values, (0, 0), 4)
        variance = cv2.GaussianBlur((values - mean) ** 2, (0, 0), 4)
        return np.clip(128 + 30 * (values - mean) / np.sqrt(variance + 25), 0, 255).astype(np.uint8)
    a, b = normalize(a), normalize(b)
    corners = cv2.goodFeaturesToTrack(a, maxCorners=1000, qualityLevel=0.02, minDistance=8,
                                      mask=mask.astype(np.uint8) * 255)
    candidates = []
    radius, search = 12, 12
    for corner in corners[:, 0] if corners is not None else []:
        x, y = np.round(corner).astype(int)
        border = radius + search + 2
        if not (border <= x < a.shape[1] - border and border <= y < a.shape[0] - border):
            continue
        patch = a[y - radius:y + radius + 1, x - radius:x + radius + 1]
        extent = radius + search
        region = b[y - extent:y + extent + 1, x - extent:x + extent + 1]
        scores = cv2.matchTemplate(region, patch, cv2.TM_CCOEFF_NORMED)
        _, peak, _, location = cv2.minMaxLoc(scores)
        px, py = location
        if peak < 0.65 or px in (0, search * 2) or py in (0, search * 2):
            continue
        others = scores.copy()
        others[max(0, py - 3):py + 4, max(0, px - 3):px + 4] = -1
        if peak - float(others.max()) < 0.03:
            continue
        refined = []
        for left, center, right in [(scores[py, px - 1], scores[py, px], scores[py, px + 1]),
                                    (scores[py - 1, px], scores[py, px], scores[py + 1, px])]:
            denominator = float(left - 2 * center + right)
            refined.append(float(np.clip(0.5 * (left - right) / denominator, -1, 1))
                           if denominator < -1e-6 else 0)
        q = [float(x + px - search + refined[0]), float(y + py - search + refined[1])]
        candidates.append({"pre_xy": [int(x), int(y)], "post_xy": q,
                           "proposal_correlation": peak, "approved": False})
    selected = []
    for candidate in sorted(candidates, key=lambda item: -item["proposal_correlation"]):
        if any(np.linalg.norm(np.array(candidate["pre_xy"]) - item["pre_xy"]) < 32
               for item in selected):
            continue
        selected.append(candidate)
    selected.sort(key=lambda item: (item["pre_xy"][1], item["pre_xy"][0]))
    destination = args.output
    destination.mkdir(parents=True, exist_ok=False)
    rgb = [np.moveaxis(pre, 0, -1), np.moveaxis(post, 0, -1)]
    for number, candidate in enumerate(selected, 1):
        candidate["control_id"] = f"C{number:02d}"
        canvas = Image.new("RGB", (480, 270), "white")
        draw = ImageDraw.Draw(canvas)
        draw.text((5, 4), f"C{number:02d}: candidate, not approved; NCC "
                  f"{candidate['proposal_correlation']:.3f}", fill="black")
        for i, coordinate in enumerate([candidate["pre_xy"], candidate["post_xy"]]):
            center = tuple(map(float, coordinate))
            crop = cv2.getRectSubPix(rgb[i], (60, 60), center)
            image = Image.fromarray(crop).resize((240, 240), Image.Resampling.NEAREST)
            mark = ImageDraw.Draw(image)
            mark.line((110, 120, 130, 120), fill="#ff00ff", width=1)
            mark.line((120, 110, 120, 130), fill="#ff00ff", width=1)
            canvas.paste(image, (i * 240, 30))
            draw.text((i * 240 + 5, 18), "pre" if i == 0 else "post", fill="black")
        canvas.save(destination / f"C{number:02d}.png")
    for start in range(0, len(selected), 8):
        canvas = Image.new("RGB", (1920, 540), "white")
        for j, candidate in enumerate(selected[start:start + 8]):
            canvas.paste(Image.open(destination / (candidate["control_id"] + ".png")),
                         ((j % 4) * 480, (j // 4) * 270))
        canvas.save(destination / f"contact-{start // 8 + 1}.png")
    output = {"image_sha256": {name: sha256(source / name)
                               for name in ["naip_pre.tif", "maxar_post.tif"]},
              "transform": list(transform), "output_pixel_size_m": 0.6,
              "reference_config_sha256": sha256(args.references),
              "footprint_snapshot_sha256": sha256(footprint_path),
              "method": "exploratory_local_contrast_corner_NCC_proposals_v1",
              "minimum_proposal_correlation": 0.65, "minimum_peak_margin": 0.03,
              "patch_radius_px": radius, "search_radius_px": search,
              "minimum_proposal_spacing_px": 32,
              "candidates": selected, "approved_count": 0,
              "warning": "Proposals only: scores do not establish stable ground correspondence. "
                         "Not consumed by registration, dataset build, or freeze."}
    (destination / "candidates.json").write_text(json.dumps(output, indent=2) + "\n")
    print("Unapproved candidates:", len(selected))


if __name__ == "__main__":
    main()
