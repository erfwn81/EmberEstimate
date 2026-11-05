"""Phase 3 dataset rules: association tags, derived labels, QC tiers and leak-free spatial splits.

Thresholds are recorded in docs/DECISIONS.md (D022). Tiers and splits never use imagery-derived
damage; labels are the original DINS strings plus fixed derived targets.
"""

import math
from collections import Counter, defaultdict

import numpy as np
from scipy.spatial import cKDTree

ASSOC_STATUSES = ("clean_match", "flagged_footprint", "single_nearby_10m", "multi_nearby",
                  "ms_fallback", "missing_footprint")
TIER_A_ASSOC = {"clean_match", "single_nearby_10m"}
TIER_A_LOCAL_RMS_M = 1.0
TIER_A_MAX_NODATA = 0.05
TIER_B_MAX_NODATA = 0.20
REGIONAL_ACCEPT_RMS_M = 1.2  # two native NAIP pixels, held-out stable-reference ties
REGIONAL_MIN_TIES = 9
SPLIT_CELL_M = 500.0
SPLIT_FRACTIONS = {"train": 0.70, "val": 0.15, "test": 0.15}
SPLIT_RATIO_TOLERANCE = 0.05
LEAK_DISTANCE_M = 50.0
SPLIT_PRIORITY = {"test": 0, "val": 1, "train": 2}
DESTROYED = "Destroyed (>50%)"
DAMAGED = {"Affected (1-9%)", "Minor (10-25%)", "Major (26-50%)"}


def assoc_status(record: dict) -> str:
    """Map an association diagnostic onto exactly one Phase 3 association tag."""
    method = record["association_method"]
    if method == "none":
        return "missing_footprint"
    if record.get("footprint_source", "").startswith("microsoft"):
        return "ms_fallback"
    if method == "unique_point_in_polygon":
        return "clean_match" if record["association_status"] == "matched" else "flagged_footprint"
    if method == "overlapping_containment":
        return "flagged_footprint"
    if method == "near_single_footprint":
        return "single_nearby_10m"
    if method == "near_multiple_footprints":
        return "multi_nearby"
    raise ValueError(f"Unknown association method {method}")


def y_binary(damage: str) -> int:
    return int(damage == DESTROYED)


def y_3class(damage: str) -> str:
    if damage == DESTROYED:
        return "destroyed"
    if damage in DAMAGED:
        return "damaged"
    if damage == "No Damage":
        return "no_damage"
    raise ValueError(f"Unmapped DINS damage label {damage!r}")


def regional_accepted(report: dict) -> bool:
    error = report.get("alignment_error_m")
    ties = report.get("validation_ties", 0) + report.get("fit_inliers", 0)
    return (error is not None and math.isfinite(error) and error <= REGIONAL_ACCEPT_RMS_M
            and ties >= REGIONAL_MIN_TIES)


def assign_tier(assoc: str, local_rms_m, regional_ok: bool, nodata_fraction: float) -> str:
    if not 0 <= nodata_fraction <= 1:
        raise ValueError("nodata fraction must be within [0, 1]")
    if (assoc in TIER_A_ASSOC and local_rms_m is not None and math.isfinite(local_rms_m)
            and local_rms_m <= TIER_A_LOCAL_RMS_M and nodata_fraction <= TIER_A_MAX_NODATA):
        return "tier_A"
    if regional_ok and assoc != "missing_footprint" and nodata_fraction <= TIER_B_MAX_NODATA:
        return "tier_B"
    return "review"


def histogram_lut(source: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Per-band uint8 lookup table mapping the source CDF onto the reference CDF.

    Inputs are (N, 3) valid-pixel samples. Applied per block (never per crop), so the
    post-fire appearance of an individual building cannot be copied into its pre crop.
    """
    if source.ndim != 2 or source.shape[1] != 3 or reference.shape[1:] != (3,):
        raise ValueError("Expected (N, 3) pixel samples")
    if not len(source) or not len(reference):
        raise ValueError("Histogram matching requires valid pixels")
    lut = np.zeros((3, 256), np.uint8)
    levels = np.arange(256)
    for band in range(3):
        src = np.bincount(source[:, band], minlength=256).cumsum() / len(source)
        ref = np.bincount(reference[:, band], minlength=256).cumsum() / len(reference)
        lut[band] = np.clip(np.interp(src, ref, levels), 0, 255).round().astype(np.uint8)
    return lut


def apply_lut(image: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Apply a (3, 256) LUT to a (3, H, W) uint8 image."""
    return np.stack([lut[band][image[band]] for band in range(3)])


def crop_nodata(valid: np.ndarray) -> float:
    if valid.size == 0:
        raise ValueError("Empty crop")
    fraction = 1.0 - float(np.mean(valid))
    if fraction >= 1.0:
        raise AssertionError("All-nodata crop")
    return fraction


def cell_of(x: float, y: float, size: float = SPLIT_CELL_M) -> str:
    return f"{math.floor(x / size)}_{math.floor(y / size)}"


def _split_cells(cells, seed, attempts):
    """Assign cells to train/val/test so building shares and destroyed ratios are balanced."""
    total = sum(n for n, _ in cells.values())
    overall = sum(d for _, d in cells.values()) / total
    best, best_score = None, math.inf
    rng = np.random.default_rng(seed)
    names = sorted(cells)
    for attempt in range(attempts):
        order = rng.permutation(len(names))
        counts = {s: [0, 0] for s in SPLIT_FRACTIONS}
        assignment = {}
        for index in order:
            name = names[index]
            n, d = cells[name]
            # Greedy: place where the building deficit is largest.
            split = max(SPLIT_FRACTIONS, key=lambda s: SPLIT_FRACTIONS[s] * total - counts[s][0])
            assignment[name] = split
            counts[split][0] += n
            counts[split][1] += d
        ratios = {s: counts[s][1] / counts[s][0] if counts[s][0] else math.inf for s in counts}
        share = {s: counts[s][0] / total for s in counts}
        ratio_gap = max(abs(r - overall) for r in ratios.values())
        share_gap = max(abs(share[s] - SPLIT_FRACTIONS[s]) for s in counts)
        score = ratio_gap + share_gap
        if score < best_score:
            best, best_score = (assignment, ratios, share, attempt, ratio_gap), score
    assignment, ratios, share, attempt, ratio_gap = best
    return assignment, {"overall_destroyed_ratio": overall, "split_destroyed_ratio": ratios,
                        "split_building_share": share, "selected_attempt": attempt,
                        "max_ratio_gap": ratio_gap, "seed": seed, "attempts": attempts}


def spatial_split(buildings, forced_test_cells, seed=20250107, attempts=4000):
    """buildings: iterable of (id, x, y, y_binary). Returns ({id: split}, {id: cell}, report).

    Forced cells go to test. Remaining cells are split 70/15/15 by cell with the destroyed
    ratio balanced within tolerance. Buildings within LEAK_DISTANCE_M of a building in a
    higher-priority split (test > val > train) move to an unused ``buffer`` group.
    """
    buildings = list(buildings)
    cell = {b[0]: cell_of(b[1], b[2]) for b in buildings}
    stats = defaultdict(lambda: [0, 0])
    for identifier, _, _, label in buildings:
        if cell[identifier] not in forced_test_cells:
            stats[cell[identifier]][0] += 1
            stats[cell[identifier]][1] += label
    assignment, report = _split_cells(dict(stats), seed, attempts)
    if report["max_ratio_gap"] > SPLIT_RATIO_TOLERANCE:
        raise ValueError(f"No split within destroyed-ratio tolerance: {report}")
    for name in forced_test_cells:
        assignment[name] = "test"
    split = {identifier: assignment[cell[identifier]] for identifier, *_ in buildings}
    split = apply_leak_buffer(buildings, split)
    report["forced_test_cells"] = len(forced_test_cells)
    report["buffer_buildings"] = sum(v == "buffer" for v in split.values())
    report["final_counts"] = dict(Counter(split.values()))
    assert_no_leakage(buildings, split, cell)
    return split, cell, report


def apply_leak_buffer(buildings, split, distance=LEAK_DISTANCE_M):
    ids = [b[0] for b in buildings]
    points = np.array([[b[1], b[2]] for b in buildings], float)
    tree = cKDTree(points)
    result = dict(split)
    for i, j in sorted(tree.query_pairs(distance)):
        a, b = ids[i], ids[j]
        if split[a] == split[b]:
            continue
        # The member of the lower-priority split (train < val < test) is excluded.
        loser = a if SPLIT_PRIORITY[split[a]] > SPLIT_PRIORITY[split[b]] else b
        result[loser] = "buffer"
    return result


def assert_no_leakage(buildings, split, cell, distance=LEAK_DISTANCE_M):
    cell_splits = defaultdict(set)
    for identifier, *_ in buildings:
        if split[identifier] != "buffer":
            cell_splits[cell[identifier]].add(split[identifier])
    shared = {c: s for c, s in cell_splits.items() if len(s) > 1}
    if shared:
        raise AssertionError(f"Cells in multiple splits: {sorted(shared)[:5]}")
    used = [b for b in buildings if split[b[0]] != "buffer"]
    if not used:
        return
    points = np.array([[b[1], b[2]] for b in used], float)
    for i, j in cKDTree(points).query_pairs(distance):
        if split[used[i][0]] != split[used[j][0]]:
            raise AssertionError(f"Buildings {used[i][0]} and {used[j][0]} leak across splits")
