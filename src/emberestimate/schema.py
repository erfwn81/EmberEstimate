"""Source-aware labels and explicit validation for accepted/review/rejected pilot records."""

import math
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from shapely import from_wkt
from shapely.errors import GEOSException

DAMAGE_LABELS = {
    "No Damage": "no_visible_damage", "Affected (1-9%)": "affected",
    "Minor (10-25%)": "minor", "Major (26-50%)": "major",
    "Destroyed (>50%)": "destroyed", "Inaccessible": "unknown_review",
}
REQUIRED = {
    "record_id", "building_id", "fire_id", "structure_type_original",
    "structure_type_normalized", "damage_label_original", "damage_label_normalized",
    "pre_image_source", "post_image_source", "pre_capture_date", "post_capture_date",
    "pre_image_path", "post_image_path", "mask_path", "footprint_source", "footprint_area_m2",
    "crs", "gsd_pre_m", "gsd_post_m", "alignment_error_px", "alignment_error_m",
    "alignment_status", "association_status", "association_method", "association_distance_m",
    "association_confidence", "review_reason", "quality_flags", "review_status", "nasa_product",
    "nasa_source_date", "nasa_auxiliary_features", "data_license_status", "dataset_split",
    "dataset_version", "footprint_wkt",
}


def parse_date(value):
    if not isinstance(value, str):
        raise ValueError("Date must be an ISO string")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def normalize_damage(original):
    return DAMAGE_LABELS.get(original, "unknown_review")


def validate_record(record, root: Path | None = None):
    """Return structural errors separately from quality issues that require retained disposition."""
    errors, issues = [], []
    missing = sorted(REQUIRED - record.keys())
    if missing:
        return ["missing_fields:" + ",".join(missing)], []
    for name in ("record_id", "building_id", "fire_id", "dataset_version"):
        if not isinstance(record[name], str) or not record[name].strip():
            errors.append("missing_identifier:" + name)
    if not all(isinstance(record[key], list) for key in ("quality_flags", "review_reason")):
        errors.append("flags_and_reasons_must_be_lists")
    if record["crs"] != "EPSG:32611":
        issues.append("incompatible_crs")
    try:
        pre, post = parse_date(record["pre_capture_date"]), parse_date(record["post_capture_date"])
        fire = date(2025, 1, 7)
        if not date(2000, 1, 1) <= pre < fire <= post <= date(2026, 10, 26):
            issues.append("impossible_or_inconsistent_capture_dates")
    except (ValueError, TypeError):
        issues.append("invalid_capture_dates")
    for name in ("gsd_pre_m", "gsd_post_m"):
        value = record[name]
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            errors.append("invalid_gsd:" + name)
    original = record["damage_label_original"]
    if original not in DAMAGE_LABELS:
        issues.append("unrecognized_original_label")
    if record["damage_label_normalized"] != normalize_damage(original):
        errors.append("label_crosswalk_mismatch")
    if record["damage_label_normalized"] == "unknown_review":
        issues.append("unknown_damage_requires_review")
    if record["structure_type_normalized"] == "unknown":
        issues.append("unknown_structure_type")
    if record["footprint_wkt"] is None:
        issues.append("missing_geometry")
    else:
        try:
            polygon = from_wkt(record["footprint_wkt"])
            if not polygon.is_valid or polygon.is_empty or polygon.area <= 0:
                issues.append("invalid_geometry")
            if abs(polygon.area - record["footprint_area_m2"]) > 0.01:
                issues.append("inconsistent_footprint_area")
        except (ValueError, TypeError, GEOSException):
            issues.append("invalid_geometry")
    if record["association_status"] != "matched":
        issues.append("unresolved_association")
    if record["alignment_status"] != "accept":
        issues.append("unacceptable_or_unmeasured_alignment")
    elif any(not isinstance(record[key], (int, float)) or not math.isfinite(record[key])
             or record[key] < 0 for key in ("alignment_error_px", "alignment_error_m")):
        errors.append("invalid_alignment_measurement")
    if record["review_status"] not in {"accepted", "review", "rejected"}:
        errors.append("invalid_review_status")
    for phase, values in record.get("crop_quality", {}).items():
        if values["valid_fraction"] < 0.98:
            issues.append("incomplete_image_coverage:" + phase)
    if record.get("mask_coverage_fraction", 1) < 0.95:
        issues.append("truncated_building_mask")
    if root is not None:
        image_grids, mask_shape = {}, None
        for key in ("pre_image_path", "post_image_path", "mask_path"):
            relative = record[key]
            if not relative:
                issues.append("missing_asset:" + key)
                continue
            path = (root / relative).resolve()
            if not path.is_relative_to(root.resolve()):
                errors.append("unsafe_asset_path:" + key)
                continue
            if not path.exists():
                issues.append("missing_asset:" + key)
                continue
            try:
                if key == "mask_path":
                    mask_array = np.asarray(Image.open(path))
                    mask_shape = mask_array.shape
                    if not np.any(mask_array):
                        issues.append("empty_building_mask")
                else:
                    with rasterio.open(path) as image:
                        image_grids[key] = (image.crs, image.transform, image.shape)
                        if image.crs is None or image.crs.to_epsg() != 32611:
                            issues.append("incompatible_image_crs:" + key)
                        if not np.any(image.dataset_mask()):
                            issues.append("all_nodata_crop:" + key)
                        else:
                            values = image.read()[:, image.dataset_mask() > 0]
                            if values.size == 0 or np.max(np.ptp(values, axis=1)) == 0:
                                issues.append("empty_crop:" + key)
            except (OSError, ValueError, rasterio.errors.RasterioError):
                issues.append("unreadable_asset:" + key)
        if len(image_grids) == 2:
            pre_grid, post_grid = image_grids.values()
            if pre_grid != post_grid:
                issues.append("incompatible_image_pair_grids")
            if mask_shape != pre_grid[2]:
                issues.append("incompatible_mask_shape")
    return sorted(set(errors)), sorted(set(issues))


def validate_dataset(records, root=None):
    counts = Counter((row.get("building_id"), row.get("fire_id")) for row in records)
    identifiers = Counter(row.get("record_id") for row in records)
    report = []
    for row in records:
        errors, issues = validate_record(row, root)
        if counts[(row.get("building_id"), row.get("fire_id"))] > 1:
            issues.append("duplicate_building_event")
        if identifiers[row.get("record_id")] > 1:
            errors.append("duplicate_record_id")
        if row.get("review_status") == "accepted" and issues:
            errors.append("accepted_record_has_blocking_quality_issues")
        report.append({"record_id": row.get("record_id"), "errors": errors,
                       "quality_issues": sorted(set(issues))})
    return report
