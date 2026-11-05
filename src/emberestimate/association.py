"""Conservative projected point/polygon associations with explicit retained dispositions."""

import math
from datetime import UTC, datetime

from shapely import STRtree
from shapely.geometry import MultiPolygon, Point, Polygon


def esri_polygon(geometry):
    rings = geometry.get("rings", []) if geometry else []
    if not rings:
        raise ValueError("missing_geometry")
    polygons = [Polygon(ring) for ring in rings]
    if any(p.is_empty or not p.is_valid or p.area <= 0 for p in polygons):
        raise ValueError("invalid_polygon")
    for i, polygon in enumerate(polygons):
        for other in polygons[i + 1:]:
            if polygon.intersection(other).area > 0 and not (
                polygon.contains(other) or other.contains(polygon)
            ):
                raise ValueError("overlapping_rings")
    depths = [sum(other.contains(polygon) for other in polygons if other is not polygon)
              for polygon in polygons]
    shells = []
    for i, polygon in enumerate(polygons):
        if depths[i] % 2:
            continue
        holes = [list(other.exterior.coords) for j, other in enumerate(polygons)
                 if depths[j] == depths[i] + 1 and polygon.contains(other)]
        shells.append(Polygon(polygon.exterior.coords, holes))
    result = shells[0] if len(shells) == 1 else MultiPolygon(shells)
    if not result.is_valid:
        raise ValueError("invalid_multipart")
    return result


def structure_type(original):
    if not original:
        return "unknown"
    text = original.lower()
    if "single family" in text:
        return "residential_single_family"
    if "multi family" in text:
        return "residential_multi_family"
    if any(term in text for term in ("mobile home", "motor home")):
        return "residential_mobile"
    if "mixed" in text:
        return "mixed_commercial_residential"
    if "commercial" in text:
        return "commercial"
    if any(term in text for term in ("school", "hospital", "church", "infrastructure")):
        return "public_institutional"
    if any(term in text for term in ("utility", "miscellaneous", "misc structure")):
        return "accessory"
    return "unknown"


def associate(labels, footprints, event_date="2025-01-07", near_m=2.0):
    """Inputs must already be EPSG:32611 (meters); no nearest-neighbor auto-acceptance."""
    if near_m < 0 or not math.isfinite(near_m):
        raise ValueError("Invalid near-distance threshold")
    polygons, invalid = {}, {}
    for index, footprint in enumerate(footprints):
        try:
            polygons[index] = esri_polygon(footprint.get("geometry"))
        except (ValueError, TypeError) as exc:
            invalid[index] = str(exc)
    # A spatial index keeps event-scale (10^4 x 10^4) association tractable; results are
    # identical to the exhaustive comparison because every candidate is re-tested exactly.
    keys = list(polygons)
    tree = STRtree([polygons[key] for key in keys])
    overlaps = set()
    for i, polygon in polygons.items():
        for position in tree.query(polygon, predicate="intersects"):
            j = keys[position]
            if j > i and polygon.intersection(polygons[j]).area > 0.01:
                overlaps.update([i, j])
    records, assignments = [], {}
    for label in labels:
        attributes = label.get("attributes", {})
        row = {"inspection_id": attributes.get("OBJECTID"), "footprint_index": None,
               "association_status": "unmatched", "association_method": "none",
               "association_distance_m": None, "association_confidence": "none",
               "review_reason": [], "candidate_footprint_indices": []}
        geometry = label.get("geometry") or {}
        coordinates = (geometry.get("x"), geometry.get("y"))
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in coordinates):
            row.update(association_status="rejected", review_reason=["invalid_inspection_point"])
            records.append(row)
            continue
        point = Point(*coordinates)
        candidates = sorted(keys[position] for position in
                            tree.query(point, predicate="dwithin", distance=near_m))
        inside = [i for i in candidates if polygons[i].contains(point)]
        nearby = [i for i in candidates if polygons[i].distance(point) <= near_m]
        row["candidate_footprint_indices"] = inside or nearby
        if len(inside) == 1:
            index = inside[0]
            row.update(footprint_index=index, association_status="matched",
                       association_method="unique_point_in_polygon", association_distance_m=0.0,
                       association_confidence="high")
        elif len(inside) > 1:
            row.update(association_status="review", association_method="overlapping_containment")
            row["review_reason"].append("point_in_multiple_footprints")
        elif len(nearby) == 1:
            index = nearby[0]
            row.update(footprint_index=index, association_status="review",
                       association_method="near_single_footprint",
                       association_distance_m=float(polygons[index].distance(point)),
                       association_confidence="low")
            row["review_reason"].append("point_outside_or_on_boundary_requires_review")
        elif len(nearby) > 1:
            row.update(association_status="review", association_method="near_multiple_footprints")
            row["review_reason"].append("multiple_nearby_footprints")
        else:
            row["review_reason"].append("missing_footprint")
        for index in row["candidate_footprint_indices"]:
            assignments.setdefault(index, []).append(len(records))
        records.append(row)
    for row, label in zip(records, labels, strict=True):
        index = row["footprint_index"]
        candidates = row["candidate_footprint_indices"]
        if any(len(assignments[i]) > 1 for i in candidates):
            row["review_reason"].append("multiple_inspections_possible_merged_footprint")
        for candidate in candidates:
            damages = {labels[i].get("attributes", {}).get("DAMAGE")
                       for i in assignments[candidate]}
            if len(damages) > 1:
                row["review_reason"].append("conflicting_labels_in_shared_footprint")
                break
        if any(i in overlaps for i in candidates):
            row["review_reason"].append("overlapping_footprints")
        if index is not None:
            polygon = polygons[index]
            attrs = footprints[index].get("attributes", {})
            if isinstance(polygon, MultiPolygon) or polygon.area > 2500:
                row["review_reason"].append("multipart_or_large_possible_merged_footprint")
            timestamp = attrs.get("IMAGE_DATE")
            if timestamp:
                date = datetime.fromtimestamp(timestamp / 1000, UTC).date().isoformat()
                if date > event_date:
                    row["review_reason"].append("post_event_footprint_imagery")
                if int(event_date[:4]) - int(date[:4]) > 10:
                    row["review_reason"].append("old_footprint_requires_staleness_review")
            else:
                row["review_reason"].append("footprint_vintage_unknown")
        category = structure_type(label.get("attributes", {}).get("STRUCTURETYPE"))
        if category == "unknown":
            row["review_reason"].append("ambiguous_structure_type")
        if category == "accessory":
            row["review_reason"].append("accessory_requires_explicit_review")
        if row["review_reason"] and row["association_status"] == "matched":
            row.update(association_status="review", association_confidence="low")
    return records, polygons, invalid
