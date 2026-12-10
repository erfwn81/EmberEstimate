"""Pooled multi-fire models and fire-stratified evaluation (protocol revision 4)."""

import json

import numpy as np
import pandas as pd

from .dataset import DYNAMIC_FEATURES, STATIC_FEATURES
from .fires import DEVELOPMENT, fire_dir
from .modeling import make_model, recall_at
from .multifire import V4_DYNAMIC, V4_STATIC

R3_FEATURES = STATIC_FEATURES + DYNAMIC_FEATURES
V4_FEATURES = V4_STATIC + V4_DYNAMIC
TRAIN_CAP = 100_000
MIN_ISSUE = 10
MONOTONE = {"log_d_known": -1, "log_d_recent": -1, "log_ember": 1, "reached_share_r300": 1}
CANDIDATES = ["V4_logistic", "V4_hgb", "V4_ensemble"]
SCORES = ["distance", "R3_palisades", "R3_pooled", *CANDIDATES]
LABELS = {"distance": "Distance to the fire only",
          "R3_palisades": "Revision 3 model (Palisades only)",
          "R3_pooled": "Revision 3 features, all fires",
          "V4_logistic": "New features, logistic, all fires",
          "V4_hgb": "New features, boosted trees, all fires",
          "V4_ensemble": "New features, average of both, all fires"}


# --------------------------------------------------------------------------- data
def usable_fires() -> list[str]:
    """Development fires whose build audit passed the >= 20 / >= 20 residential rule."""
    keep = []
    for fire in DEVELOPMENT:
        audit = fire_dir(fire) / "audit.json"
        if audit.exists() and json.loads(audit.read_text())["eligible_fire"]:
            keep.append(fire)
    return keep


def load_rows(fire: str, population: str) -> pd.DataFrame:
    """At-risk forecast rows of one fire joined to static features and the label."""
    directory = fire_dir(fire)
    buildings = pd.read_parquet(directory / "buildings.parquet")
    columns = sorted(set(["record_id", "x", "y", "block", "destroyed", "damage_code",
                          "inspected", "arrival_observed"] + STATIC_FEATURES + V4_STATIC))
    buildings = buildings[[c for c in columns if c in buildings]]
    rows = pd.read_parquet(directory / "rows.parquet")
    rows = rows[~rows["reached"]]
    frame = rows.merge(buildings, on="record_id", how="inner", validate="many_to_one")
    if population == "inspected":
        frame = frame[frame["inspected"].astype(bool)]
    frame = frame.drop(columns=["reached"]).reset_index(drop=True)
    floats = frame.select_dtypes("float64").columns
    frame[floats] = frame[floats].astype("float32")  # halves memory; ranks are unchanged
    frame["fire"] = fire
    frame["issue"] = pd.to_datetime(frame["issue"], utc=True)
    arrival = pd.to_datetime(frame["arrival_observed"])
    if arrival.dt.tz is None:
        arrival = arrival.dt.tz_localize("UTC")
    frame["hours_to_arrival"] = (arrival - frame["issue"]).dt.total_seconds() / 3600
    frame["distance"] = -frame["d_known_m"]
    return frame


def sample(frame: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """At most TRAIN_CAP rows of one fire for fitting (random, fixed seed)."""
    return frame.sample(TRAIN_CAP, random_state=seed) if len(frame) > TRAIN_CAP else frame


def _fire_weight(frame: pd.DataFrame, full_rows: int) -> pd.Series:
    """Row weight so the fire's total equals sqrt(full_rows), whatever the sample size."""
    return pd.Series(np.sqrt(full_rows) / len(frame), index=frame.index)


def pool(parts: dict[str, pd.DataFrame], sizes: dict[str, int]) -> pd.DataFrame:
    frames = []
    for fire, part in parts.items():
        if len(part):  # a fire whose homes were all inside the fire area at the first forecast
            frames.append(part.assign(weight=_fire_weight(part, sizes[fire])))
    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------------------------------- models
def fit(kind: str, train: pd.DataFrame):
    """Fit one revision 4 model; returns an object with predict(frame) -> probability."""
    from sklearn.ensemble import HistGradientBoostingClassifier

    weight = train["weight"].to_numpy() if "weight" in train else None
    if weight is not None:
        # Only relative weights are registered (1/sqrt(rows) per fire). Rescaling to mean 1
        # keeps the fixed revision 3 hyperparameters (l2_regularization, C) on the scale they
        # had with unweighted rows; tiny weights would otherwise inflate their effect.
        weight = weight / weight.mean()
    if kind in ("R3_palisades", "R3_pooled"):
        model = make_model("hgb", R3_FEATURES)
        model.fit(train[R3_FEATURES], train["destroyed"], sample_weight=weight)
        return _Wrapped(model, R3_FEATURES)
    if kind == "V4_logistic":
        model = make_model("logistic", V4_FEATURES)
        model.fit(train[V4_FEATURES], train["destroyed"], model__sample_weight=weight)
        return _Wrapped(model, V4_FEATURES)
    if kind == "V4_hgb":
        constraints = [MONOTONE.get(f, 0) for f in V4_FEATURES]
        model = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300,
                                               l2_regularization=1.0, random_state=0,
                                               monotonic_cst=constraints)
        model.fit(train[V4_FEATURES], train["destroyed"], sample_weight=weight)
        return _Wrapped(model, V4_FEATURES)
    raise ValueError(kind)


class _Wrapped:
    def __init__(self, model, features):
        self.model, self.features = model, features

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(frame[self.features])[:, 1]


def score_all(train: pd.DataFrame, target: pd.DataFrame, kinds) -> dict[str, np.ndarray]:
    out = {kind: fit(kind, train).predict(target) for kind in kinds}
    if "V4_logistic" in out and "V4_hgb" in out:
        out["V4_ensemble"] = (out["V4_logistic"] + out["V4_hgb"]) / 2
    return out


# --------------------------------------------------------------------------- metrics
def weighted_auc(y: np.ndarray, score: np.ndarray, weight: np.ndarray | None = None) -> float:
    """ROC-AUC with tie handling and optional (bootstrap-count) weights."""
    weight = np.ones(len(y)) if weight is None else np.asarray(weight, float)
    keep = weight > 0
    y, score, weight = np.asarray(y)[keep], np.asarray(score, float)[keep], weight[keep]
    _, inverse = np.unique(score, return_inverse=True)
    positive = np.bincount(inverse, weights=weight * y)
    negative = np.bincount(inverse, weights=weight * (1 - y))
    total_pos, total_neg = positive.sum(), negative.sum()
    if total_pos == 0 or total_neg == 0:
        return float("nan")
    below = np.cumsum(negative) - negative
    return float(np.sum(positive * (below + 0.5 * negative)) / (total_pos * total_neg))


def eligible(frame: pd.DataFrame, minimum: int = MIN_ISSUE) -> list:
    counts = frame.groupby("issue")["destroyed"].agg(["sum", "count"])
    keep = counts[(counts["sum"] >= minimum) & (counts["count"] - counts["sum"] >= minimum)]
    return list(keep.index)


def fire_metrics(frame: pd.DataFrame, columns) -> dict:
    issues = eligible(frame)
    out = {"eligible_issues": len(issues), "at_risk_rows": int(len(frame)),
           "buildings": int(frame["record_id"].nunique()),
           "destroyed_buildings": int(frame.drop_duplicates("record_id")["destroyed"].sum())}
    if not issues:
        return out
    sub = frame[frame["issue"].isin(issues)]
    for column in columns:
        aucs, recalls = [], []
        for _, part in sub.groupby("issue"):
            aucs.append(weighted_auc(part["destroyed"].to_numpy(), part[column].to_numpy()))
            recalls.append(recall_at(part["destroyed"], part[column], 0.10))
        out[column] = {"macro_roc_auc": float(np.nanmean(aucs)),
                       "macro_recall_at_10pct": float(np.nanmean(recalls)),
                       "per_issue_auc": [float(a) for a in aucs]}
    out["issues"] = [str(i) for i in issues]
    return out


def _groups(score: np.ndarray) -> np.ndarray:
    return np.unique(score, return_inverse=True)[1]


def _grouped_auc(y: np.ndarray, groups: np.ndarray, weight: np.ndarray) -> float:
    """weighted_auc with the tie groups of the scores precomputed (bootstrap inner loop)."""
    positive = np.bincount(groups, weights=weight * y)
    negative = np.bincount(groups, weights=weight * (1 - y))
    total_pos, total_neg = positive.sum(), negative.sum()
    if total_pos == 0 or total_neg == 0:
        return float("nan")
    below = np.cumsum(negative) - negative
    return float(np.sum(positive * (below + 0.5 * negative)) / (total_pos * total_neg))


def stratified_bootstrap(frames: dict[str, pd.DataFrame], columns, reps: int,
                         seed: int = 0, base: str | None = None) -> dict:
    """Mean over fires of the macro AUC over eligible issues, resampling 937.5 m blocks
    within each fire (same resample for every column); paired differences vs ``base``."""
    rng = np.random.default_rng(seed)
    prepared = []
    for frame in frames.values():
        issues = eligible(frame)
        if not issues:
            continue
        sub = frame[frame["issue"].isin(issues)].reset_index(drop=True)
        codes, uniques = pd.factorize(sub["block"])
        y = sub["destroyed"].to_numpy().astype(float)
        parts = []
        for issue in issues:
            index = np.flatnonzero((sub["issue"] == issue).to_numpy())
            parts.append((index, y[index],
                          {c: _groups(sub[c].to_numpy()[index]) for c in columns}))
        prepared.append((codes, len(uniques), parts))
    draws = {c: np.empty(reps) for c in columns}
    for r in range(reps):
        per_fire = {c: [] for c in columns}
        for codes, n_blocks, parts in prepared:
            weight = np.bincount(rng.integers(0, n_blocks, n_blocks),
                                 minlength=n_blocks)[codes].astype(float)
            weights = [weight[index] for index, _, _ in parts]
            for column in columns:
                values = [_grouped_auc(y_i, groups[column], w)
                          for (_, y_i, groups), w in zip(parts, weights, strict=True)]
                per_fire[column].append(np.nanmean(values))
        for column in columns:
            draws[column][r] = np.nanmean(per_fire[column])
    out = {c: {"ci95": [float(np.nanpercentile(draws[c], 2.5)),
                        float(np.nanpercentile(draws[c], 97.5))]} for c in columns}
    if base:
        for column in columns:
            if column == base:
                continue
            diff = draws[column] - draws[base]
            out[f"{column}_minus_{base}"] = {
                "ci95": [float(np.nanpercentile(diff, 2.5)),
                         float(np.nanpercentile(diff, 97.5))],
                "share_above_zero": float(np.nanmean(diff > 0))}
    return out
