"""Build a Phase 3 version (Palisades or Eaton): registered 224 px crops, tiers and splits.

  crops     per block (resumable, parallel): regional + local registration, crops, .npz
  finalize  tiers, labels, spatial splits, records, sidecars, manifests; staging -> version dir
Never overwrites an existing version directory. Does not train.
"""

import argparse
import hashlib
import json
import os
import pickle
import resource
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from shapely.geometry import Point, box, shape

from emberestimate.association import esri_polygon, structure_type
from emberestimate.manifest import canonical_bytes, create_manifest
from emberestimate.phase3 import (
    LARGE_SHIFT_M,
    MIN_FOOTPRINT_M2,
    REVIEW_STRUCTURE_TYPES,
    apply_lut,
    assign_tier,
    assoc_status,
    cell_of,
    coarse_shift,
    crop_nodata,
    histogram_lut,
    regional_accepted,
    spatial_split,
    y_3class,
    y_binary,
)
from emberestimate.provenance import sha256
from emberestimate.raster import building_mask, cut, registered_crop
from emberestimate.registration import measure_translation, reference_mask
from emberestimate.schema import normalize_damage, validate_dataset

VERSION = "emberestimate-palisades-v0.3"  # v0.2: pre-D024 freeze, kept unchanged
SOURCE = Path("data/phase3/palisades")
OUTPUT = Path("data/phase3") / VERSION
STAGING = Path("data/phase3") / (VERSION + ".staging")
POSTING = 0.30517578125
CROP_PX = 224
LOCAL_WINDOW_PX = 132  # 40.3 m local refinement window
MISSING_SQUARE_M = 15.0
URBAN_MIN_RECORDS = 100  # D023: a block with >= 100 DINS records is "urban"
FULL_MASK = {"width_fraction": 0, "corridors": [], "polygons": [[[0, 0], [1, 0], [1, 1], [0, 1]]]}
PRE = {
    "naip": {"file": "naip_pre", "label": "naip_20240506", "source": "USDA NAIP",
             "date": "2024-05-06", "gsd": 0.6},
    "maxar": {"file": "maxar_pre", "label": "maxar_wv03_20241221_10400100A17B5900",
              "source": "Maxar Open Data", "date": "2024-12-21", "gsd": 0.35},
}
POST = {
    "maxar_post": {"label": "maxar_wv03_20250115_10400100A0B73800", "date": "2025-01-15",
                   "gsd": 0.34},
    "maxar_post_fill": {"label": "maxar_ge01_20250116_105001004042BF00", "date": "2025-01-16",
                        "gsd": 0.48},
}
VARIANTS = {"uniform_naip": "naip", "ge01_post": "naip", "maxar_pre": "maxar"}
EVENT = "palisades"
EVENTS = {
    "palisades": {"version": "emberestimate-palisades-v0.3", "source": "data/phase3/palisades",
                  "prefix": "palisades", "maxar_pre_catalog": "10400100A17B5900",
                  "imagery_log": "data/phase3/imagery.log", "force_maxar_zone_to_test": True,
                  "pre": PRE, "post": POST},
    # D026. Eaton is evaluation-only; its block split exists only for a secondary fine-tune.
    "eaton": {"version": "emberestimate-eaton-v0.1", "source": "data/phase3/eaton",
              "prefix": "eaton", "maxar_pre_catalog": "10400100A17E8600",
              "imagery_log": "data/phase3/eaton_imagery.log", "force_maxar_zone_to_test": False,
              "pre": {"naip": {"file": "naip_pre", "label": "naip_2024", "source": "USDA NAIP",
                               "date": "2024-05-08", "gsd": 0.6,
                               "note": "quarter-quads flown 2024-05-06 to 2024-05-08"},
                      "maxar": {"file": "maxar_pre",
                                "label": "maxar_wv03_20250101_10400100A17E8600",
                                "source": "Maxar Open Data", "date": "2025-01-01",
                                "gsd": 0.36}},
              "post": {"maxar_post": {"label": "maxar_wv03_20250114_10400100A07CE400",
                                      "date": "2025-01-14", "gsd": 0.32},
                       "maxar_post_fill": {"label": "maxar_ge01_20250110_1050010040277300",
                                           "date": "2025-01-10", "gsd": 0.42}}},
}
UNLABELLED = {"Inaccessible"}  # no damage observed: kept, tier review, never scored


def configure_event(event):
    global EVENT, VERSION, SOURCE, OUTPUT, STAGING, PRE, POST
    settings = EVENTS[event]
    EVENT, VERSION = event, settings["version"]
    SOURCE = Path(settings["source"])
    OUTPUT = Path("data/phase3") / VERSION
    STAGING = Path("data/phase3") / (VERSION + ".staging")
    PRE, POST = settings["pre"], settings["post"]


def load_json(path):
    return json.loads(Path(path).read_text())


def token(objectid):
    prefix = EVENTS[EVENT]["prefix"]
    return hashlib.sha256(f"{prefix}:DINS:{objectid}".encode()).hexdigest()[:16]


def chosen_polygon(record, label, footprints):
    """Footprint per assoc rules: matched/nearest polygon, else a fixed 15 m square."""
    source = footprints[record.get("footprint_source", "ornl_fema_usa_structures")]
    point = Point(label["geometry"]["x"], label["geometry"]["y"])
    candidates = record["candidate_footprint_indices"]
    index = record["footprint_index"]
    if index is None and candidates:
        # multi_nearby (or overlapping containment): nearest polygon, ambiguity recorded.
        index = min(candidates, key=lambda i: esri_polygon(source[i]["geometry"]).distance(point))
    if index is None:
        half = MISSING_SQUARE_M / 2
        return box(point.x - half, point.y - half, point.x + half, point.y + half), None
    return esri_polygon(source[index]["geometry"]), source[index]["attributes"]


def prepare():
    dins = load_json(SOURCE / "dins_all.geojson")["features"]
    association = load_json(SOURCE / "association.json")
    if not association.get("fallback_applied"):
        raise ValueError("Run the Microsoft fallback step before building")
    plan = load_json(SOURCE / "block_plan.json")
    footprints = {"ornl_fema_usa_structures": load_json(SOURCE / "footprints_usa.json")["features"],
                  "microsoft_ml_2026_02_03": load_json(SOURCE / "footprints_ms.json")["features"]}
    pre_items = [e for e in load_json(SOURCE / "maxar_items.json")["items"]
                 if e["item"]["properties"]["catalog_id"] == EVENTS[EVENT]["maxar_pre_catalog"]]
    from shapely.ops import unary_union
    maxar_zone = unary_union([shape(e["item"]["properties"]["proj:geometry"]) for e in pre_items])
    buildings = []
    for feature, record in zip(dins, association["records"], strict=True):
        attributes = feature["properties"]
        if record["inspection_id"] != attributes["OBJECTID"]:
            raise ValueError("Association/DINS order mismatch")
        label = {"geometry": dict(zip("xy", feature["geometry"]["coordinates"], strict=True))}
        polygon, foot_attrs = chosen_polygon(record, label, footprints)
        tag = assoc_status(record)
        point = Point(label["geometry"]["x"], label["geometry"]["y"])
        buildings.append({
            "objectid": attributes["OBJECTID"], "token": token(attributes["OBJECTID"]),
            "damage": attributes["DAMAGE"], "structure": attributes["STRUCTURETYPE"],
            "x": point.x, "y": point.y, "assoc_status": tag,
            "association": {k: record[k] for k in (
                "association_status", "association_method", "association_distance_m",
                "association_confidence", "review_reason", "footprint_source")},
            "candidate_count": len(record["candidate_footprint_indices"]),
            "footprint_wkt": polygon.wkt, "footprint_area_m2": float(polygon.area),
            "footprint_image_date_ms": (foot_attrs or {}).get("IMAGE_DATE"),
            "footprint_build_key": (foot_attrs or {}).get("BUILD_ID"),
            "block": plan["buildings"][str(attributes["OBJECTID"])]["block"],
            "in_maxar_zone": bool(maxar_zone.intersects(point))})
    return buildings, footprints, maxar_zone


def read_block(name, block, grid=None):
    import rasterio
    from rasterio.warp import Resampling, reproject

    path = SOURCE / "blocks" / name / f"{block}.tif"
    if not path.exists():
        return None
    with rasterio.open(path) as source:
        data, valid = source.read(), source.dataset_mask() > 0
        transform = source.transform
    if grid is None or (abs(transform.a - POSTING) < 1e-9 and data.shape[1:] == grid[1]):
        return data, valid, transform
    # NAIP: upsample native ~0.6 m to the 0.305 m Maxar grid (bilinear; recorded per record).
    target_transform, shape_ = grid
    out = np.zeros((3, *shape_), np.uint8)
    out_valid = np.zeros(shape_, np.uint8)
    for band in range(3):
        reproject(data[band], out[band], src_transform=transform, src_crs="EPSG:32611",
                  dst_transform=target_transform, dst_crs="EPSG:32611",
                  resampling=Resampling.bilinear)
    reproject(valid.astype(np.uint8), out_valid, src_transform=transform, src_crs="EPSG:32611",
              dst_transform=target_transform, dst_crs="EPSG:32611",
              resampling=Resampling.nearest)
    return out, out_valid > 0, target_transform


def strip(report):
    return {k: v for k, v in report.items() if k != "ties"}


def pixel(transform, x, y):
    col, row = ~transform * (x, y)
    return int(np.floor(col)), int(np.floor(row))


def crop_bounds(transform, x, y, size=CROP_PX):
    col, row = pixel(transform, x, y)
    left = transform.c + (col - size // 2) * POSTING
    top = transform.f - (row - size // 2) * POSTING
    return (left, top - size * POSTING, left + size * POSTING, top)


def window(array, transform, x, y, size):
    col, row = pixel(transform, x, y)
    r0, c0 = row - size // 2, col - size // 2
    if array.ndim == 3:
        return array[:, r0:r0 + size, c0:c0 + size]
    return array[r0:r0 + size, c0:c0 + size]


def choose_post(fractions, order):
    """First source in ``order`` that fully covers the crop, else the most complete one."""
    for key in order:
        if fractions.get(key, 0) >= 0.999:
            return key
    return max(fractions, key=fractions.get)


def process_block(task):
    block, members, exclusion_wkts = task
    import cv2
    from shapely import from_wkt

    cv2.setNumThreads(1)
    result_path = STAGING / "blocks" / f"{block}.json"
    if result_path.exists():
        return block, "cached"
    posts = {name: read_block(name, block) for name in POST}
    if all(v is None for v in posts.values()):
        # No post-fire imagery covers this block (Eaton edge): keep the buildings listed as
        # uncovered instead of inventing crops.
        uncovered = [{"objectid": b["objectid"], "reason": "no_post_imagery_in_block"}
                     for b in members]
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text(json.dumps({"block": block, "registration": {}, "coarse": {},
                                           "records": [], "uncovered": uncovered}))
        return block, f"0 (uncovered {len(uncovered)})"
    reference = next(v for v in posts.values() if v is not None)
    transform, grid_shape = reference[2], reference[0].shape[1:]
    pres = {key: read_block(spec["file"], block, (transform, grid_shape))
            for key, spec in PRE.items()}
    exclusions = [from_wkt(w) for w in exclusion_wkts]
    registration, coarse, stable, luts = {}, {}, {}, {}
    for pre_key, pre in pres.items():
        if pre is None:
            continue
        for post_key, post in posts.items():
            if post is None:
                continue
            pair = f"{pre_key}->{post_key}"
            stable[pair] = reference_mask(grid_shape, transform, exclusions, FULL_MASK,
                                          pre[1] & post[1])
            if stable[pair].sum() < 1000:
                registration[pair] = {"alignment_status": "unmeasurable",
                                      "alignment_error_m": None, "reason": "no_overlap"}
                coarse[pair] = {"confident": False, "coarse_shift_m": None,
                                "reason": "no_overlap"}
                continue
            # D023 eligibility alignment; fine registration below is a diagnostic only.
            coarse[pair] = coarse_shift(np.moveaxis(pre[0], 0, -1), np.moveaxis(post[0], 0, -1),
                                        stable[pair], POSTING)
            report = measure_translation(np.moveaxis(pre[0], 0, -1),
                                         np.moveaxis(post[0], 0, -1), stable[pair], POSTING)
            registration[pair] = strip(report) | {"stable_pixels": int(stable[pair].sum())}
            # Block-level histogram LUT on stable (non-building) pixels; never per crop.
            sample = np.flatnonzero(stable[pair].ravel())[::7]
            luts[pair] = histogram_lut(pre[0].reshape(3, -1)[:, sample].T,
                                       post[0].reshape(3, -1)[:, sample].T)
    records, uncovered = [], []
    for done, building in enumerate(members, 1):
        if done % 500 == 0:
            print(f"  {block}: {done}/{len(members)} buildings", flush=True)
        polygon = from_wkt(building["footprint_wkt"])
        centroid = polygon.centroid
        bounds = crop_bounds(transform, centroid.x, centroid.y)
        post_fraction = {}
        for key, post in posts.items():
            if post is not None:
                _, valid, _ = cut(post[0], post[1], transform, bounds, POSTING)
                post_fraction[key] = float(valid.mean())
        if max(post_fraction.values(), default=0.0) == 0.0:
            uncovered.append({"objectid": building["objectid"],
                              "reason": "no_post_imagery_in_crop"})
            continue

        main_post = choose_post(post_fraction, ["maxar_post", "maxar_post_fill"])  # D021
        ge01_post = choose_post(post_fraction, ["maxar_post_fill", "maxar_post"])  # D023a
        variants = [("uniform_naip", "naip", main_post), ("ge01_post", "naip", ge01_post)]
        if building["in_maxar_zone"] and pres["maxar"]:
            variants.append(("maxar_pre", "maxar", main_post))
        local_cache = {}
        for variant, pre_key, post_key in variants:
            post = posts[post_key]
            post_crop, post_valid, crop_transform = cut(post[0], post[1], transform, bounds,
                                                        POSTING)
            mask = building_mask(polygon, crop_transform, post_valid.shape)
            pre = pres[pre_key]
            pair = f"{pre_key}->{post_key}"
            regional = registration.get(pair, {"alignment_status": "unmeasurable",
                                               "alignment_error_m": None})
            if pair not in local_cache:  # variants sharing a source pair share the diagnostic
                local_cache[pair] = {"alignment_status": "unmeasurable",
                                     "alignment_error_m": None, "reason": "no_stable_reference"}
                windows = [np.moveaxis(window(pre[0], transform, centroid.x, centroid.y,
                                              LOCAL_WINDOW_PX), 0, -1),
                           np.moveaxis(window(post[0], transform, centroid.x, centroid.y,
                                              LOCAL_WINDOW_PX), 0, -1),
                           window(stable[pair], transform, centroid.x, centroid.y,
                                  LOCAL_WINDOW_PX) if pair in stable else None]
                if pair in stable and windows[0].shape[:2] == (LOCAL_WINDOW_PX,) * 2:
                    local_cache[pair] = strip(measure_translation(*windows, POSTING))
            local = local_cache[pair]
            block_coarse = coarse.get(pair, {"confident": False, "coarse_shift_m": None,
                                             "reason": "no_pair"})
            if block_coarse["confident"]:
                used = "coarse_phase_correlation"
                shift = (block_coarse["shift_x_px"], block_coarse["shift_y_px"])
            else:
                used, shift = "none_georeference", (0.0, 0.0)
            # Displacement is post minus pre; move pre onto the post grid (negated shift).
            move = {"correction_applied": shift != (0.0, 0.0),
                    "shift_x_px": -shift[0], "shift_y_px": -shift[1]}
            pre_raw, pre_valid, _ = registered_crop(pre[0], pre[1], transform, bounds,
                                                    POSTING, move)
            if pre_raw.shape != (3, CROP_PX, CROP_PX) or post_crop.shape != pre_raw.shape:
                raise AssertionError(f"Crop shape {pre_raw.shape} for {building['token']}")
            if not pre_valid.any():
                # NAIP covers every building; Maxar pre does not always reach the crop.
                if variant == "maxar_pre":
                    continue
                uncovered.append({"objectid": building["objectid"],
                                  "reason": f"no_pre_imagery_in_crop:{variant}"})
                continue
            pre_nodata, post_nodata = crop_nodata(pre_valid), crop_nodata(post_valid)
            pre_matched = apply_lut(pre_raw, luts[pair]) if pair in luts else pre_raw
            record_id = f"{EVENTS[EVENT]['prefix']}-{building['token']}-{variant}"
            relative = f"{variant}/crops/{record_id}.npz"
            path = STAGING / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(path, pre=pre_matched, pre_raw=pre_raw, post=post_crop,
                                mask=mask[None], pre_valid=pre_valid, post_valid=post_valid)
            records.append({
                "objectid": building["objectid"], "variant": variant, "record_id": record_id,
                "npz": relative, "pre_key": pre_key, "post_key": post_key,
                "post_valid_fraction_by_source": post_fraction,
                "regional": regional, "regional_pair": pair, "local": local,
                "coarse": block_coarse,
                "registration_used": used, "applied_shift_px": list(shift),
                "pre_nodata": pre_nodata, "post_nodata": post_nodata,
                "histogram_matched": pair in luts,
                "mask_pixels": int(mask.sum()),
                "mask_fraction": min(1.0, float(mask.sum()) * POSTING ** 2 / polygon.area)})
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps({"block": block, "registration": registration,
                                       "coarse": coarse, "records": records,
                                       "uncovered": uncovered}))
    return block, len(records) if not uncovered else f"{len(records)} (uncovered {len(uncovered)})"


def step_crops(workers, limit=None, partial=False, timeout_s=900):
    buildings, footprints, _ = prepare()
    by_block = defaultdict(list)
    for building in buildings:
        by_block[building["block"]].append(building)
    if partial:  # only blocks whose every planned source is on disk (resume later)
        plan_blocks = load_json(SOURCE / "block_plan.json")["blocks"]
        needed = {"pre": "maxar_pre", "post": "maxar_post", "fill": "maxar_post_fill"}

        def complete(name):
            files = ["naip_pre"] + [d for flag, d in needed.items() if plan_blocks[name][flag]]
            return all((SOURCE / "blocks" / d / f"{name}.tif").exists() for d in files)

        # The acquisition log line is written only after every file of a block is closed.
        log = Path(EVENTS[EVENT]["imagery_log"])
        logged = {line.split()[2].rstrip(";") for line in log.read_text().splitlines()
                  if line.startswith("block ")} if log.exists() else set()
        by_block = {k: v for k, v in by_block.items() if complete(k) and k in logged}
    exclusions = []
    for source in footprints.values():
        for feature in source:
            try:
                exclusions.append(esri_polygon(feature["geometry"]))
            except ValueError:
                continue
    from shapely import STRtree
    tree = STRtree(exclusions)
    tasks = []
    plan = load_json(SOURCE / "block_plan.json")
    for block in sorted(by_block)[:limit]:
        column, row = map(int, block.split("_"))
        left, bottom = column * plan["block_m"], row * plan["block_m"]
        margin, size = plan["margin_m"], plan["block_m"]
        area = box(left - margin, bottom - margin, left + size + margin, bottom + size + margin)
        polygons = [exclusions[i] for i in tree.query(area)]
        # Every DINS point is excluded too (10 m), regardless of its label.
        polygons += [Point(b["x"], b["y"]).buffer(10) for b in buildings
                     if area.contains(Point(b["x"], b["y"]))]
        tasks.append((block, by_block[block], [p.wkt for p in polygons]))
    STAGING.mkdir(parents=True, exist_ok=True)
    (STAGING / "tasks").mkdir(exist_ok=True)
    pending = [t for t in tasks if not (STAGING / "blocks" / f"{t[0]}.json").exists()]
    print(f"{len(tasks) - len(pending)} blocks cached, {len(pending)} to build", flush=True)
    # Each block runs in a freshly started interpreter with a hard timeout. Forking pool workers
    # from a threaded parent (Pool maxtasksperchild) deadlocked on a futex once; a new process
    # per block also returns all block-sized memory to the system afterwards.
    failed = []

    def run(task):
        block = task[0]
        path = STAGING / "tasks" / f"{block}.pkl"
        path.write_bytes(pickle.dumps(task))
        command = [sys.executable, __file__, "crop-block", block, "--event", EVENT] + (
            ["--dry-run"] if VERSION.endswith("-dryrun") else [])
        started = time.perf_counter()
        try:
            subprocess.run(command, check=True, timeout=timeout_s)
            status = "ok"
        except subprocess.TimeoutExpired:
            status = f"FAILED timeout after {timeout_s} s"
        except subprocess.CalledProcessError as exc:
            status = f"FAILED exit {exc.returncode}"
        if status != "ok":
            failed.append(block)
        path.unlink(missing_ok=True)
        return block, status, time.perf_counter() - started

    with ThreadPoolExecutor(workers) as pool:  # threads only launch subprocesses
        for done, (block, status, seconds) in enumerate(pool.map(run, pending), 1):
            print(f"{done}/{len(pending)} {block}: {status} in {seconds:.0f} s", flush=True)
    if failed:
        print("Failed blocks:", " ".join(failed), flush=True)


def step_crop_block(block):
    task = pickle.loads((STAGING / "tasks" / f"{block}.pkl").read_bytes())
    _, status = process_block(task)
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"  {block}: {status} records, peak RSS {peak_mb:.0f} MB", flush=True)


def step_restage(source):
    """Stage this version from a frozen one: copy block results, hard-link crop files.

    Crops are byte-identical (same hashes, no extra disk); sidecars, records and manifests
    are rewritten by ``finalize``. The source version is never modified.
    """
    source = Path(source)
    if STAGING.exists() or OUTPUT.exists():
        raise FileExistsError("Fresh staging and output directories required")
    (STAGING / "blocks").mkdir(parents=True)
    for path in sorted((source / "blocks").glob("*.json")):
        (STAGING / "blocks" / path.name).write_bytes(path.read_bytes())
    linked = 0
    for variant in VARIANTS:
        target = STAGING / variant / "crops"
        target.mkdir(parents=True)
        for path in (source / variant / "crops").glob("*.npz"):
            os.link(path, target / path.name)
            linked += 1
    (STAGING / "restaged_from.json").write_text(json.dumps(
        {"source": str(source), "source_manifests": {
            v: sha256(source / v / "manifest.json") for v in VARIANTS}}, indent=2) + "\n")
    print(f"Staged {STAGING} from {source}: {linked} crops hard-linked")


def step_finalize(partial=False):
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} exists; versions are immutable")
    buildings, _, maxar_zone = prepare()
    by_id = {b["objectid"]: b for b in buildings}
    by_id_all = dict(by_id)
    results, block_registration, block_coarse = defaultdict(list), {}, {}
    uncovered = []
    for path in sorted((STAGING / "blocks").glob("*.json")):
        block = load_json(path)
        uncovered += block.get("uncovered", [])
        block_registration[block["block"]] = block["registration"]
        block_coarse[block["block"]] = block["coarse"]
        for record in block["records"]:
            results[record["variant"]].append(record)
    built = {r["objectid"] for r in results["uniform_naip"]}
    missing = {u["objectid"] for u in uncovered if not u["reason"].endswith(":maxar_pre")}
    if built | missing != set(by_id):
        if not partial:
            raise ValueError(f"{len(set(by_id) - built)} buildings have no uniform_naip crop")
        buildings = [b for b in buildings if b["objectid"] in built]
        by_id = {b["objectid"]: b for b in buildings}
    if missing:
        # Kept, with reasons, outside the records (no imagery to crop). Never silently dropped.
        (STAGING / "uncovered.json").write_text(json.dumps(
            [u | {"damage": by_id_all[u["objectid"]]["damage"],
                  "structure": by_id_all[u["objectid"]]["structure"]}
             for u in uncovered], indent=2) + "\n")
        buildings = [b for b in buildings if b["objectid"] in built]
        by_id = {b["objectid"]: b for b in buildings}
    # D024: the split unit is the 937.5 m imagery block; blocks touching Maxar-pre go to test.
    block_m = load_json(SOURCE / "block_plan.json")["block_m"]

    def block_core(name):
        column, row = map(int, name.split("_"))
        return box(column * block_m, row * block_m, (column + 1) * block_m, (row + 1) * block_m)

    forced = ({b["block"] for b in buildings if maxar_zone.intersects(block_core(b["block"]))}
              if EVENTS[EVENT]["force_maxar_zone_to_test"] else set())
    block_counts = Counter(b["block"] for b in buildings)
    split, unit, split_report = spatial_split(
        [(b["objectid"], b["x"], b["y"],
          0 if b["damage"] in UNLABELLED else y_binary(b["damage"])) for b in buildings], forced,
        unit={b["objectid"]: b["block"] for b in buildings}, strict=False)
    split_report["unit"] = "imagery_block_937.5m"
    created = datetime.now(UTC).isoformat()
    summary = {"split_report": split_report, "forced_test_blocks": sorted(forced),
               "block_registration": block_registration, "block_coarse": block_coarse}
    for variant, rows in results.items():
        records = []
        for result in rows:
            building = by_id[result["objectid"]]
            pre, post = PRE[result["pre_key"]], POST[result["post_key"]]
            nodata = max(result["pre_nodata"], result["post_nodata"])
            local_rms = result["local"].get("alignment_error_m")
            regional_ok = regional_accepted(result["regional"])
            coarse = result["coarse"]
            spread = coarse.get("quadrant_spread_m") if coarse["confident"] else None
            tier = assign_tier(building["assoc_status"], coarse["confident"], spread, nodata,
                               result["mask_fraction"], structure_type=building["structure"],
                               footprint_area_m2=building["footprint_area_m2"])
            unlabelled = building["damage"] in UNLABELLED
            if unlabelled:
                tier = "review"
            flags = ["unlabelled_" + building["damage"].lower()] if unlabelled else []
            if (building["structure"] in REVIEW_STRUCTURE_TYPES
                    or building["footprint_area_m2"] < MIN_FOOTPRINT_M2):
                flags.append("d024_small_or_unverifiable_structure")
            if nodata > 0.20:
                flags.append("nodata_over_20_percent")
            if result["post_key"] == "maxar_post_fill" and variant != "ge01_post":
                flags.append("post_from_ge01_fill")
            if building["assoc_status"] == "multi_nearby":
                flags.append(f"nearest_of_{building['candidate_count']}_candidates")
            if building["assoc_status"] == "missing_footprint":
                flags.append("fixed_15m_square_mask")
            if result["local"]["alignment_status"] == "unmeasurable":
                flags.append("local_registration_unmeasurable")
            if not coarse["confident"]:
                flags.append("coarse_unmeasurable_georeference_fallback")
            elif coarse["coarse_shift_m"] > LARGE_SHIFT_M:
                flags.append("large_shift")
            if variant == "ge01_post" and result["post_key"] != "maxar_post_fill":
                flags.append("ge01_unavailable_wv03_fallback")
            if result["mask_fraction"] < 0.5:
                flags.append("footprint_mask_truncated_off_building")
            record = {
                "record_id": result["record_id"], "dataset_version": VERSION,
                "variant": variant, "fire_id": f"{EVENTS[EVENT]['prefix']}_2025",
                "building_id": "ee-" + building["token"],
                "inspection_source_id": building["objectid"],
                "structure_type_original": building["structure"],
                "structure_type_normalized": structure_type(building["structure"]),
                "damage_label_original": building["damage"],
                "damage_label_normalized": normalize_damage(building["damage"]),
                "y_binary": None if unlabelled else y_binary(building["damage"]),
                "y_3class": "unknown" if unlabelled else y_3class(building["damage"]),
                "pre_source": pre["label"], "post_source": post["label"],
                "pre_image_source": pre["source"], "post_image_source": "Maxar Open Data",
                "pre_capture_date": pre["date"], "post_capture_date": post["date"],
                "gsd_pre_m": pre["gsd"], "gsd_post_m": post["gsd"],
                "output_pixel_size_m": POSTING, "crop_size_px": CROP_PX,
                "pre_resampled": ("bilinear upsampling from 0.59997 m NAIP export"
                                  if result["pre_key"] == "naip" else "none (native posting)"),
                "pre_image_path": result["npz"], "post_image_path": result["npz"],
                "mask_path": result["npz"], "crs": "EPSG:32611",
                "footprint_wkt": building["footprint_wkt"],
                "footprint_area_m2": building["footprint_area_m2"],
                "footprint_source": ("fixed_15m_square" if building["assoc_status"] ==
                                     "missing_footprint" else
                                     building["association"]["footprint_source"]),
                "assoc_status": building["assoc_status"],
                **{k: v for k, v in building["association"].items() if k != "footprint_source"},
                "review_reason": list(building["association"]["review_reason"]),
                "inspection_xy_utm": [building["x"], building["y"]],
                "block": building["block"], "cell": cell_of(building["x"], building["y"]),
                "split_unit": "imagery_block", "split_unit_id": unit[building["objectid"]],
                "dataset_split": split[building["objectid"]],
                "test_subset": ("maxar_zone" if building["block"] in forced else
                                "random_blocks") if split[building["objectid"]] == "test" else None,
                "in_maxar_zone": building["in_maxar_zone"],
                "regional_registration": result["regional"],
                "regional_pair": result["regional_pair"],
                "regional_accepted": regional_ok,
                "local_registration": result["local"], "local_rms_m": local_rms,
                "coarse_alignment": coarse,
                "coarse_confident": coarse["confident"],
                "coarse_dx_m": coarse.get("coarse_dx_m"), "coarse_dy_m": coarse.get("coarse_dy_m"),
                "coarse_shift_m": coarse.get("coarse_shift_m"),
                "coarse_response": coarse.get("response"),
                "shift_confidence": {"confident": coarse["confident"],
                                     "response": coarse.get("response"),
                                     "agreeing_quadrants": coarse.get("agreeing_quadrants")},
                "quadrant_spread_m": coarse.get("quadrant_spread_m"),
                "mask_fraction": result["mask_fraction"],
                "urban_block": block_counts[building["block"]] >= URBAN_MIN_RECORDS,
                "registration_used": result["registration_used"],
                "applied_shift_px": result["applied_shift_px"],
                "alignment_error_px": result["local"].get("alignment_error_px"),
                "alignment_error_m": local_rms,
                "alignment_status": result["local"]["alignment_status"],
                "pre_nodata_fraction": result["pre_nodata"],
                "post_nodata_fraction": result["post_nodata"],
                "histogram_matched": result["histogram_matched"],
                "histogram_matching": "per block (pre->post CDF on stable non-building pixels)",
                "tier": tier, "quality_flags": flags, "review_status": "review",
                "training_eligible": (variant == "uniform_naip" and tier in ("tier_A", "tier_B")
                                      and split[building["objectid"]] in ("train", "val")),
                "nasa_product": None, "nasa_source_date": None, "nasa_auxiliary_features": None,
                "data_license_status": ("Maxar CC BY-NC 4.0 (noncommercial research only); "
                                        "DINS derivative/training rights unresolved"),
                "publication_eligible": False,
                "asset_sha256": {"npz": sha256(STAGING / result["npz"])}}
            (STAGING / result["npz"]).with_suffix(".json").write_text(
                json.dumps(record, indent=2) + "\n")
            records.append(record)
        validation = validate_dataset(records)
        errors = [row for row in validation if row["errors"]]
        if errors:
            raise ValueError(f"{variant}: structural errors {errors[:3]}")
        manifest, ordered = create_manifest(
            records, created_at=created,
            source_versions={"dins": sha256(SOURCE / "dins_all.geojson"),
                             "association": sha256(SOURCE / "association.json"),
                             "block_plan": sha256(SOURCE / "block_plan.json")},
            limitations=["automated QC tiers replace manual acceptance (D022-D024)",
                         "splits by 937.5 m imagery block (D024); CIs must resample blocks",
                         "fine registration is a diagnostic; coarse alignment gates tiers",
                         "pre-fire NAIP is 0.6 m upsampled; May 2024 season",
                         "Microsoft fallback footprints may postdate the fire",
                         "DINS labels are not re-derived from imagery",
                         "maxar_pre variant is test/ablation only",
                         "ge01_post variant is a validation-only post-source ablation"])
        directory = STAGING / variant
        (directory / "records.json").write_bytes(canonical_bytes(ordered))
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (directory / "validation.json").write_text(json.dumps(validation) + "\n")
        print(variant, len(records), "records")
    (STAGING / "build_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    os.rename(STAGING, OUTPUT)
    print("Frozen", OUTPUT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["crops", "crop-block", "restage", "finalize"])
    parser.add_argument("--source", help="restage: frozen version directory to reuse")
    parser.add_argument("block", nargs="?", help="crop-block: block name")
    parser.add_argument("--timeout", type=int, default=900, help="crops: seconds per block")
    parser.add_argument("--workers", type=int, default=1)  # ~3.3 GB per block process
    parser.add_argument("--limit", type=int)
    parser.add_argument("--dry-run", action="store_true",
                        help="build only finished blocks under a separate '-dryrun' version")
    parser.add_argument("--available-only", action="store_true",
                        help="crops: process only blocks whose imagery is already acquired")
    parser.add_argument("--event", choices=list(EVENTS), default="palisades")
    args = parser.parse_args()
    configure_event(args.event)
    global VERSION, OUTPUT, STAGING
    if args.dry_run:
        VERSION += "-dryrun"
        OUTPUT = OUTPUT.with_name(VERSION)
        STAGING = STAGING.with_name(VERSION + ".staging")
    if args.step == "crops":
        step_crops(args.workers, args.limit, partial=args.dry_run or args.available_only,
                   timeout_s=args.timeout)
    elif args.step == "crop-block":
        step_crop_block(args.block)
    elif args.step == "restage":
        step_restage(args.source)
    else:
        step_finalize(partial=args.dry_run)


if __name__ == "__main__":
    main()
