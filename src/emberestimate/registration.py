"""Deterministic non-ML translation measurements on explicitly selected stable references."""

import cv2
import numpy as np


def reference_mask(shape, transform, footprints, specification, valid):
    from rasterio.features import rasterize
    from shapely.geometry import mapping

    height, width = shape
    mask = np.zeros(shape, np.uint8)
    scale = np.array([width, height])
    thickness = max(1, round(width * specification["width_fraction"]))
    for corridor in specification["corridors"]:
        points = np.round(np.array(corridor) * scale).astype(np.int32)
        cv2.polylines(mask, [points], False, 1, thickness)
    for polygon in specification.get("polygons", []):
        points = np.round(np.array(polygon) * scale).astype(np.int32)
        cv2.fillPoly(mask, [points], 1)
    if footprints:
        excluded = rasterize([(mapping(polygon.buffer(3)), 1) for polygon in footprints],
                             out_shape=shape, transform=transform, dtype="uint8")
        mask[excluded > 0] = 0
    # These explicitly inspected unchanged roof patches are a separate reference type.
    # They carry parallax/height caveats and are never selected using DINS damage labels.
    for polygon in specification.get("visually_stable_roof_windows", []):
        points = np.round(np.array(polygon) * scale).astype(np.int32)
        cv2.fillPoly(mask, [points], 1)
    return (mask > 0) & valid


def alignment_status(error_px, error_m):
    if error_px is None or error_m is None:
        return "unmeasurable"
    if error_px <= 1.5 and error_m <= 0.5:
        return "accept"
    if error_px <= 4.0 and error_m <= 1.5:
        return "review"
    return "reject"


def gray(image):
    if image.ndim == 2:
        return image.astype(np.uint8)
    return cv2.cvtColor(image.astype(np.uint8), cv2.COLOR_RGB2GRAY)


def template_ties(pre, post, mask, radius=10, search=12):
    """Mutual normalized template matches confined to explicit stable road corridors.

    This fallback measures correspondence, not damage. Texture, peak uniqueness and reverse
    consistency are checked before splitting ties into fit/validation sets.
    """
    ties = []
    height, width = pre.shape
    border = radius + search + 2
    for y in range(border, height - border, 16):
        for x in range(border, width - border, 16):
            if not mask[y, x]:
                continue
            selection = mask[y - radius:y + radius + 1, x - radius:x + radius + 1]
            patch = pre[y - radius:y + radius + 1, x - radius:x + radius + 1]
            if np.mean(selection) < 0.5 or np.std(patch) < 8:
                continue
            extent = radius + search
            region = post[y - extent:y + extent + 1, x - extent:x + extent + 1]
            scores = cv2.matchTemplate(region, patch, cv2.TM_CCOEFF_NORMED)
            _, peak, _, loc = cv2.minMaxLoc(scores)
            px, py = loc
            if peak < 0.8 or px in (0, 2 * search) or py in (0, 2 * search):
                continue
            rivals = scores.copy()
            rivals[max(0, py - 3):py + 4, max(0, px - 3):px + 4] = -1
            if peak - float(rivals.max()) < 0.04:
                continue
            offsets = []
            for left, center, right in [(scores[py, px - 1], scores[py, px], scores[py, px + 1]),
                                        (scores[py - 1, px], scores[py, px], scores[py + 1, px])]:
                denominator = float(left - 2 * center + right)
                offset = 0.5 * float(left - right) / denominator if denominator < -1e-6 else 0
                offsets.append(float(np.clip(offset, -1, 1)))
            qx, qy = x + px - search, y + py - search
            reverse_patch = post[qy - radius:qy + radius + 1, qx - radius:qx + radius + 1]
            reverse_region = pre[qy - extent:qy + extent + 1, qx - extent:qx + extent + 1]
            if reverse_region.shape != region.shape:
                continue
            reverse = cv2.matchTemplate(reverse_region, reverse_patch, cv2.TM_CCOEFF_NORMED)
            _, reverse_peak, _, reverse_loc = cv2.minMaxLoc(reverse)
            back = np.array([qx, qy]) + np.array(reverse_loc) - search
            if reverse_peak < 0.8 or np.linalg.norm(back - [x, y]) > 1.5:
                continue
            ties.append((np.array([x, y], dtype=float),
                         np.array([qx + offsets[0], qy + offsets[1]])))
    return ties


def flow_ties(pre, post, mask):
    """Forward/backward optical-flow ties with local appearance checks, no learned model."""
    corners = cv2.goodFeaturesToTrack(pre, maxCorners=1200, qualityLevel=0.01,
                                      minDistance=12, mask=mask.astype(np.uint8) * 255)
    if corners is None:
        return []
    options = {"winSize": (21, 21), "maxLevel": 3,
               "criteria": (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 0.01)}
    forward, ok0, _ = cv2.calcOpticalFlowPyrLK(pre, post, corners, None, **options)
    backward, ok1, _ = cv2.calcOpticalFlowPyrLK(post, pre, forward, None, **options)
    ties = []
    height, width = pre.shape
    for p0, p1, back, a, b in zip(corners[:, 0], forward[:, 0], backward[:, 0],
                                  ok0[:, 0], ok1[:, 0], strict=True):
        if not a or not b or np.linalg.norm(p0 - back) > 0.5 or np.linalg.norm(p1 - p0) > 64:
            continue
        if any(not (12 <= p[0] < width - 12 and 12 <= p[1] < height - 12) for p in (p0, p1)):
            continue
        patch0 = cv2.getRectSubPix(pre, (21, 21), tuple(p0)).astype(np.float32)
        patch1 = cv2.getRectSubPix(post, (21, 21), tuple(p1)).astype(np.float32)
        if np.std(patch0) < 8 or np.std(patch1) < 8:
            continue
        correlation = np.corrcoef(patch0.ravel(), patch1.ravel())[0, 1]
        if correlation >= 0.85:
            ties.append((p0.astype(float), p1.astype(float)))
    return ties


def measure_translation(pre, post, stable_mask, pixel_size_m, minimum_ties=9):
    """Match SIFT road/reference features; fit translation and evaluate held-out correspondences.

    Displacement is post minus pre, in columns/rows. Every third descriptor match is held out
    BEFORE fitting; validation residuals are not filtered using the fitted model. No measurement
    is inferred for textureless/insufficient or poorly distributed references.
    """
    if pre.shape != post.shape or stable_mask.shape != pre.shape[:2]:
        raise ValueError("Images and stable mask must share a grid")
    if not np.isfinite(pixel_size_m) or pixel_size_m <= 0:
        raise ValueError("Positive pixel size required")
    cv2.setNumThreads(1)
    cv2.setRNGSeed(0)
    mask = stable_mask.astype(np.uint8) * 255
    sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=0.02, edgeThreshold=10)
    kp0, desc0 = sift.detectAndCompute(gray(pre), mask)
    kp1, desc1 = sift.detectAndCompute(gray(post), mask)
    empty = {"method": "stable_reference_sift_translation_holdout_v1",
             "alignment_status": "unmeasurable", "alignment_error_px": None,
             "alignment_error_m": None, "before_error_px": None, "before_error_m": None,
             "shift_x_px": None, "shift_y_px": None, "ties": [],
             "reference_pixels": int(np.sum(stable_mask))}
    ties = []
    sift_available = desc0 is not None and desc1 is not None and len(desc0) >= 2 and len(desc1) >= 2
    if sift_available:
        matcher = cv2.BFMatcher(cv2.NORM_L2)
        forward = matcher.knnMatch(desc0, desc1, k=2)
        reverse = matcher.knnMatch(desc1, desc0, k=2)
        reverse_good = {a.queryIdx: a.trainIdx for a, b in reverse
                        if a.distance < 0.70 * b.distance}
        for a, b in forward:
            if a.distance >= 0.70 * b.distance or reverse_good.get(a.trainIdx) != a.queryIdx:
                continue
            p0, p1 = np.array(kp0[a.queryIdx].pt), np.array(kp1[a.trainIdx].pt)
            if np.linalg.norm(p1 - p0) > 64:
                continue
            # SIFT may detect several orientations at one location; retain one spatial tie.
            if any(np.linalg.norm(p0 - old[0]) < 3 for old in ties):
                continue
            ties.append((p0, p1))
    method = empty["method"]
    if len(ties) < minimum_ties:
        ties = template_ties(gray(pre), gray(post), stable_mask)
        method = "stable_reference_mutual_NCC_translation_holdout_v1"
    # Select the descriptor family by correspondence support, before fitting/validation.
    # Do not choose a method based on a smaller held-out residual.
    flow = flow_ties(gray(pre), gray(post), stable_mask)
    if len(flow) > len(ties):
        ties = flow
        method = "stable_reference_forward_backward_LK_translation_holdout_v1"
    if len(ties) < minimum_ties:
        reason = ("insufficient_reference_texture" if not sift_available and not ties
                  else "insufficient_unique_stable_ties")
        return empty | {"reason": reason, "candidate_ties": len(ties)}
    pre_points = np.array([tie[0] for tie in ties])
    post_points = np.array([tie[1] for tie in ties])
    displacement = post_points - pre_points
    validation = np.arange(len(ties)) % 3 == 0
    training = ~validation
    train_displacement = displacement[training]
    initial = np.median(train_displacement, axis=0)
    inliers = np.linalg.norm(train_displacement - initial, axis=1) <= 2.0
    if np.sum(inliers) < 5 or np.mean(inliers) < 0.5:
        return empty | {"reason": "inconsistent_reference_motion", "candidate_ties": len(ties)}
    shift = np.median(train_displacement[inliers], axis=0)
    before = np.linalg.norm(displacement[validation], axis=1)
    after = np.linalg.norm(displacement[validation] - shift, axis=1)
    before_rms = float(np.sqrt(np.mean(before ** 2)))
    after_rms = float(np.sqrt(np.mean(after ** 2)))
    # Do not apply a correction that worsens held-out residuals.
    applied = bool(after_rms < before_rms)
    final = after_rms if applied else before_rms
    report = empty | {
        "method": method,
        "alignment_status": alignment_status(final, final * pixel_size_m),
        "alignment_error_px": final, "alignment_error_m": final * pixel_size_m,
        "before_error_px": before_rms, "before_error_m": before_rms * pixel_size_m,
        "after_candidate_error_px": after_rms,
        "shift_x_px": float(shift[0]), "shift_y_px": float(shift[1]),
        "shift_x_m": float(shift[0] * pixel_size_m),
        "shift_y_m": float(-shift[1] * pixel_size_m),
        "correction_applied": applied, "fit_inliers": int(np.sum(inliers)),
        "validation_ties": int(np.sum(validation)),
        "validation_p95_px": float(np.percentile(after if applied else before, 95)),
        "reason": "measured_on_explicit_reference_mask",
    }
    report["ties"] = [{"pre_xy": p0.tolist(), "post_xy": p1.tolist(),
                       "held_out": bool(validation[i])} for i, (p0, p1) in enumerate(ties)]
    return report


def correct_translation(image, valid, report):
    if not report.get("correction_applied"):
        return image.copy(), valid.copy()
    matrix = np.float32([[1, 0, -report["shift_x_px"]], [0, 1, -report["shift_y_px"]]])
    size = (image.shape[1], image.shape[0])
    corrected = cv2.warpAffine(image, matrix, size, flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT)
    corrected_valid = cv2.warpAffine(valid.astype(np.uint8), matrix, size,
                                    flags=cv2.INTER_NEAREST) > 0
    return corrected, corrected_valid


def local_measurement(regional, center_xy, radius_px, pixel_size_m):
    """Refit using nearby fit ties; keep the same independent held-out tie identities."""
    ties = [tie for tie in regional["ties"]
            if np.linalg.norm(np.array(tie["pre_xy"]) - center_xy) <= radius_px]
    training = [tie for tie in ties if not tie["held_out"]]
    validation = [tie for tie in ties if tie["held_out"]]
    result = {"method": "local_stable_reference_translation_holdout_v1",
              "alignment_status": "unmeasurable", "alignment_error_px": None,
              "alignment_error_m": None, "before_error_px": None, "before_error_m": None,
              "correction_applied": False, "local_radius_m": radius_px * pixel_size_m,
              "fit_ties": len(training), "validation_ties": len(validation)}
    if len(training) < 5 or len(validation) < 3:
        return result | {"reason": "insufficient_local_stable_reference_ties"}
    def displacement(tie):
        return np.array(tie["post_xy"]) - np.array(tie["pre_xy"])
    fit = np.array([displacement(tie) for tie in training])
    shift = np.median(fit, axis=0)
    inliers = np.linalg.norm(fit - shift, axis=1) <= 2
    if np.sum(inliers) < 5:
        return result | {"reason": "inconsistent_local_ties"}
    shift = np.median(fit[inliers], axis=0)
    holdout = np.array([displacement(tie) for tie in validation])
    before = float(np.sqrt(np.mean(np.sum(holdout ** 2, axis=1))))
    after = float(np.sqrt(np.mean(np.sum((holdout - shift) ** 2, axis=1))))
    applied = after < before
    error = after if applied else before
    return result | {"alignment_status": alignment_status(error, error * pixel_size_m),
                     "alignment_error_px": error, "alignment_error_m": error * pixel_size_m,
                     "before_error_px": before, "before_error_m": before * pixel_size_m,
                     "after_candidate_error_px": after,
                     "shift_x_px": float(shift[0]), "shift_y_px": float(shift[1]),
                     "correction_applied": applied, "fit_inliers": int(np.sum(inliers)),
                     "reason": "measured_on_local_held_out_reference_ties"}
