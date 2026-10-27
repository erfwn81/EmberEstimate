"""Group results and conservative review triggers; no unsupported OOD detector."""

import numpy as np

from .metrics import classification_metrics


def review_prediction(
    probabilities,
    *,
    quality_flags=(),
    alignment="unmeasurable",
    association="unresolved",
    model_version="unverified",
    dataset_version="unverified",
    calibrated=False,
    synthetic=False,
    preliminary_loss=None,
    high_loss_threshold=1000000,
):
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 1 or not np.isfinite(p).all() or (p < 0).any() or not np.isclose(p.sum(), 1):
        raise ValueError("Valid probability vector required")
    entropy = float(-np.sum(p * np.log(np.clip(p, 1e-12, 1))))
    normalized_entropy = entropy / np.log(len(p)) if len(p) > 1 else 0.0
    reasons = list(quality_flags)
    if p.max() < 0.7:
        reasons.append("low_maximum_probability")
    if normalized_entropy > 0.7:
        reasons.append("high_predictive_entropy")
    if alignment != "accept":
        reasons.append("poor_or_unknown_alignment")
    if association != "matched":
        reasons.append("uncertain_footprint_association")
    if p[-1] >= 0.2 and p.max() < 0.7:
        reasons.append("severe_damage_possible_with_uncertainty")
    if preliminary_loss is not None and preliminary_loss >= high_loss_threshold:
        reasons.append("high_illustrative_loss")
    if not calibrated:
        reasons.append("confidence_not_calibrated")
    if synthetic:
        reasons.append("synthetic_software_example_not_a_real_assessment")
    return {
        "predicted_class_index": int(p.argmax()),
        "class_probabilities": p.tolist(),
        "calibrated_confidence": float(p.max()) if calibrated else None,
        "maximum_probability": float(p.max()),
        "uncertainty_score": normalized_entropy,
        "quality_flags": list(quality_flags),
        "human_review_required": bool(reasons),
        "human_review_reasons": sorted(set(reasons)),
        "model_version": model_version,
        "dataset_version": dataset_version,
        "synthetic": synthetic,
        "out_of_distribution_status": "not_measured",
    }


def grouped_metrics(labels, probabilities, groups):
    y, p, g = np.asarray(labels), np.asarray(probabilities), np.asarray(groups)
    return {str(key): classification_metrics(y[g == key], p[g == key]) for key in np.unique(g)}


def clustered_macro_f1_interval(labels, probabilities, groups, seed=17, repetitions=200):
    unique = np.unique(groups)
    if len(unique) < 5:
        return {"interval": None, "reason": "fewer_than_five_independent_groups"}
    y, p, g = np.asarray(labels), np.asarray(probabilities), np.asarray(groups)
    rng, values = np.random.default_rng(seed), []
    for _ in range(repetitions):
        indices = np.concatenate(
            [np.flatnonzero(g == group) for group in rng.choice(unique, len(unique), replace=True)]
        )
        values.append(classification_metrics(y[indices], p[indices])["macro_f1"])
    return {
        "interval": np.quantile(values, [0.025, 0.975]).tolist(),
        "method": "cluster_bootstrap_percentile",
        "groups": len(unique),
    }
