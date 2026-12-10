"""Revision 8 pilot building blocks (exploratory until a revision 8 is registered).

The Camp test (revision 7, D049) showed the pooled models at chance in the first hours of a
fast urban fire, following static inputs (slope, wildland fuel, few neighbours) while the
fire-based inputs barely varied. This module adds what the revision 8 pilots compare:

* training weights aligned with the hours when homes are lost: inside a fire, each issue
  time's share of the weight is proportional to the destroyed homes still ahead at that time
  ("dw_*" schemes), and fires weighted by their destroyed homes;
* feature sets without the static inputs (building density, terrain, wildland fuel) and
  their within-issue ranks.

Camp and Mountain, whose single tests are complete, are development fires here.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import dataset, pooled, v7

DEVELOPMENT_EXTRA = ["mountain", "camp"]  # revision 4 and 7 test fires, each scored once
STATIC = [f for f in pooled.V4_FEATURES if f in dataset.STATIC_FEATURES]
REL_STATIC = ["rel_bld_count_r100", "rel_dist_wildland_m"]
FEATURES = {**v7.FEATURES,
            "V4s": [f for f in pooled.V4_FEATURES if f not in STATIC],
            "V7s": [f for f in v7.FEATURES["V7"] if f not in STATIC and f not in REL_STATIC]}
BIG_FIRES = 1000  # destroyed homes; Woolsey, Palisades, Eaton and Camp


def development_fires() -> list[str]:
    """Revision 4's usable fires plus Mountain and Camp (empty fires drop out on loading)."""
    return [*pooled.usable_fires(), *DEVELOPMENT_EXTRA]


def fire_total(scheme: str, rows: int, destroyed: int) -> float:
    """Total training weight of one fire; ``scheme`` without the "dw_" prefix."""
    if scheme in ("equal", "bal_equal"):
        return 1.0
    if scheme in ("sqrt_destroyed", "bal_sqrt_destroyed"):
        return float(np.sqrt(max(destroyed, 1)))
    if scheme in ("destroyed", "bal_destroyed"):
        return float(max(destroyed, 1))
    return v7.fire_total(scheme, rows, destroyed)


def issue_weight(part: pd.DataFrame, destroyed_by_issue: pd.Series, total: float) -> np.ndarray:
    """Weights of a fire's sampled rows: each issue's share of ``total`` is proportional to
    the destroyed homes still ahead at that issue (counted on all the fire's rows); inside
    the issue, destroyed and not-destroyed rows each carry half. Issues with no destroyed
    home ahead get no weight."""
    share = destroyed_by_issue / max(float(destroyed_by_issue.sum()), 1.0)
    y = part["destroyed"].to_numpy().astype(bool)
    issue = part["issue"]
    positives = issue[y].value_counts()
    negatives = issue[~y].value_counts()
    s = issue.map(share).fillna(0.0).to_numpy(float)
    n_pos = issue.map(positives).fillna(0).to_numpy(float)
    n_neg = issue.map(negatives).fillna(0).to_numpy(float)
    return np.where(y, s * total / 2 / np.maximum(n_pos, 1), s * total / 2 / np.maximum(n_neg, 1))


class Pool(v7.Pool):
    """Revision 7's samples plus the "dw_*" and "bal_destroyed" schemes."""

    def __init__(self, frames: dict[str, pd.DataFrame]):
        super().__init__(frames)
        self.by_issue = {f: frames[f].groupby("issue")["destroyed"].sum() for f in frames}

    def rows(self, others: list[str], scheme: str) -> pd.DataFrame:
        if not (scheme.startswith("dw_") or scheme == "bal_destroyed"):
            return super().rows(others, scheme)
        frames = []
        for fire in others:
            part = self.balanced[fire]
            if not len(part):
                continue
            if scheme.startswith("dw_"):
                total = fire_total(scheme[3:], self.sizes[fire], self.destroyed[fire])
                weight = issue_weight(part, self.by_issue[fire], total)
            else:
                total = fire_total(scheme, self.sizes[fire], self.destroyed[fire])
                weight = v7.balanced_weight(part, total)
            frames.append(part.assign(weight=weight))
        return pd.concat(frames, ignore_index=True)
