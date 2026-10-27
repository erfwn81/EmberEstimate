"""Illustrative direct structural loss with bounded scenario uncertainty, not validated losses."""

import numpy as np


def vector(values, name):
    result = np.asarray(values, dtype=float)
    if result.ndim != 1 or not len(result) or not np.isfinite(result).all():
        raise ValueError(f"Finite nonempty {name} vector required")
    return result


def bounded_expectation(probabilities, ratios, radius, maximize=False):
    lower, upper = np.maximum(0, probabilities - radius), np.minimum(1, probabilities + radius)
    allocation = lower.copy()
    remaining = 1 - allocation.sum()
    for index in np.argsort(ratios) if not maximize else np.argsort(-ratios):
        extra = min(remaining, upper[index] - allocation[index])
        allocation[index] += extra
        remaining -= extra
    if abs(remaining) > 1e-7:
        raise ValueError("Infeasible probability bounds")
    return float(allocation @ ratios)


def estimate_loss(
    probabilities,
    cost,
    ratio_lower,
    ratio_central,
    ratio_upper,
    *,
    probability_radius=0.1,
    source="hypothetical scenario",
    vintage="not_applicable",
    building_id="illustrative",
):
    p = vector(probabilities, "probability")
    lo, mid, hi = [
        vector(values, "damage ratio") for values in (ratio_lower, ratio_central, ratio_upper)
    ]
    if not (len(p) == len(lo) == len(mid) == len(hi)):
        raise ValueError("Class and ratio dimensions differ")
    if (p < 0).any() or not np.isclose(p.sum(), 1) or not 0 <= probability_radius <= 1:
        raise ValueError("Probabilities must be normalized and uncertainty radius in [0,1]")
    if (lo < 0).any() or (hi > 1).any() or (lo > mid).any() or (mid > hi).any():
        raise ValueError("Require 0 <= lower <= central <= upper <= 1")
    expected_ratio = float(p @ mid)
    result = {
        "building_id": building_id,
        "illustrative": True,
        "expected_damage_ratio": expected_ratio,
        "source": source,
        "vintage": vintage,
        "expected_loss": None,
        "lower_estimate": None,
        "upper_estimate": None,
        "uncertainty_reasons": [
            "uncalibrated_damage_ratios",
            "probability_sensitivity_bounds",
            "replacement_cost_scenario",
        ],
        "interval_type": "scenario_envelope_not_a_confidence_interval",
    }
    if cost is None:
        return result | {
            "missing_cost": True,
            "uncertainty_reasons": result["uncertainty_reasons"] + ["missing_cost"],
        }
    values = vector(cost, "cost")
    if len(values) != 3 or values[0] < 0 or not values[0] <= values[1] <= values[2]:
        raise ValueError("Cost must be nonnegative ordered lower/central/upper")
    return result | {
        "missing_cost": False,
        "expected_loss": float(values[1] * expected_ratio),
        "lower_estimate": float(values[0] * bounded_expectation(p, lo, probability_radius)),
        "upper_estimate": float(
            values[2] * bounded_expectation(p, hi, probability_radius, maximize=True)
        ),
    }


def aggregate_losses(records):
    ordered = sorted(records, key=lambda row: row["building_id"])
    if len({row["building_id"] for row in ordered}) != len(ordered):
        raise ValueError("Duplicate building would double count loss")
    complete = [row for row in ordered if row["expected_loss"] is not None]
    return {
        "illustrative": True,
        "buildings": len(ordered),
        "included": len(complete),
        "missing_cost": len(ordered) - len(complete),
        **{
            field: float(sum(row[field] for row in complete)) if complete else None
            for field in ("expected_loss", "lower_estimate", "upper_estimate")
        },
        "interval_type": "sum_of_scenario_bounds_no_independence_assumption",
    }
