"""Revision 7 building blocks: training weights, feature sets and learners for pooled models.

Revision 4 weighted each fire by sqrt(at-risk rows) and kept each fire's own share of
destroyed rows. This module adds the alternatives explored before revision 7 was registered:
class-balanced weights inside each fire (destroyed and not-destroyed rows carry equal weight,
so fires cannot be told apart by their loss rate), each home's features expressed as its rank
among the homes still ahead of the fire at the same issue time (the comparison the per-issue
AUC makes), feature sets without the issue-level variables, more monotone constraints and
stronger regularisation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import pooled
from .modeling import make_model

# Within-issue percentile features. Direction +1: a higher raw value is riskier; -1: a lower
# raw value is riskier (the feature is ranked on its negative); 0: ranked as is.
RELATIVE = {"log_d_known": -1, "log_d_recent": -1, "log_ember": 1, "reached_share_r300": 1,
            "wind_push": 1, "downwind_km": 0, "gust_building": 1, "log_frp_near": 1,
            "approach_m_per_h": 1, "bld_count_r100": 0, "dist_wildland_m": -1}
REL_FEATURES = [f"rel_{f}" for f in RELATIVE]
# Identical for every home at one issue time; they can only act through interactions.
ISSUE_LEVEL = ["has_viirs", "hours_since_ignition", "log_fire_area_km2", "log_area_ratio_3h"]
FEATURES = {"V4": pooled.V4_FEATURES,
            "V4n": [f for f in pooled.V4_FEATURES if f not in ISSUE_LEVEL],
            "V7": pooled.V4_FEATURES + REL_FEATURES,
            "R3": pooled.R3_FEATURES}
MONOTONE = {"base": dict(pooled.MONOTONE),
            "rel": {**pooled.MONOTONE, "rel_log_d_known": 1, "rel_log_d_recent": 1,
                    "rel_log_ember": 1, "rel_reached_share_r300": 1},
            "plus": {**pooled.MONOTONE, "approach_m_per_h": 1, "wind_push": 1,
                     "gust_building": 1, "log_frp_near": 1, "dist_wildland_m": -1},
            "none": {}}
HGB = {"base": dict(max_depth=4, learning_rate=0.05, max_iter=300, l2_regularization=1.0),
       "strong": dict(max_depth=3, learning_rate=0.05, max_iter=300, l2_regularization=10.0,
                      min_samples_leaf=500)}
SAMPLE_CAP, POSITIVE_CAP = 100_000, 50_000


def add_relative(frame: pd.DataFrame) -> pd.DataFrame:
    """Percentile in (0, 1] of each RELATIVE feature among the rows of the same issue.

    One frame holds one fire, so an issue is a fire's set of at-risk homes at time t; ranks
    use only that set and the features at t, so the information rule is unchanged.
    """
    issue = frame["issue"]
    for feature, direction in RELATIVE.items():
        values = frame[feature] if direction >= 0 else -frame[feature]
        frame[f"rel_{feature}"] = (values.groupby(issue).rank(pct=True, method="average")
                                   .astype("float32"))
    return frame


def destroyed_homes(frame: pd.DataFrame) -> int:
    return int(frame.drop_duplicates("record_id")["destroyed"].sum())


def sample(frame: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """At most SAMPLE_CAP rows, keeping every destroyed row up to POSITIVE_CAP (seed 0)."""
    if len(frame) <= SAMPLE_CAP:
        return frame
    positive = frame[frame["destroyed"] == 1]
    negative = frame[frame["destroyed"] == 0]
    if len(positive) > POSITIVE_CAP:
        positive = positive.sample(POSITIVE_CAP, random_state=seed)
    negative = negative.sample(min(len(negative), SAMPLE_CAP - len(positive)),
                               random_state=seed)
    return pd.concat([positive, negative]).sort_index()


def balanced_weight(part: pd.DataFrame, total: float) -> np.ndarray:
    """Half of the fire's total weight on its destroyed rows, half on the others."""
    y = part["destroyed"].to_numpy().astype(bool)
    n_pos, n_neg = max(int(y.sum()), 1), max(int((~y).sum()), 1)
    return np.where(y, total / 2 / n_pos, total / 2 / n_neg)


def fire_total(scheme: str, rows: int, destroyed: int) -> float:
    if scheme == "bal_sqrt_rows":
        return float(np.sqrt(rows))
    if scheme == "bal_sqrt_destroyed":
        return float(np.sqrt(max(destroyed, 1)))
    if scheme == "bal_equal":
        return 1.0
    raise ValueError(scheme)


class Pool:
    """Per-fire training samples, drawn once; ``rows(others, scheme)`` pools them.

    Scheme "rev4" reproduces revision 4 exactly (random TRAIN_CAP rows per fire, each fire's
    total weight sqrt(at-risk rows), natural class ratio); the "bal_*" schemes keep every
    destroyed row (up to POSITIVE_CAP) and balance the classes inside each fire.
    """

    def __init__(self, frames: dict[str, pd.DataFrame]):
        self.sizes = {f: len(frames[f]) for f in frames}
        self.destroyed = {f: destroyed_homes(frames[f]) for f in frames}
        self.rev4 = {f: pooled.sample(frames[f]) for f in frames}
        self.balanced = {f: sample(frames[f]) for f in frames}

    def rows(self, others: list[str], scheme: str) -> pd.DataFrame:
        if scheme == "rev4":
            return pooled.pool({f: self.rev4[f] for f in others}, self.sizes)
        frames = []
        for fire in others:
            part = self.balanced[fire]
            if len(part):
                total = fire_total(scheme, self.sizes[fire], self.destroyed[fire])
                frames.append(part.assign(weight=balanced_weight(part, total)))
        return pd.concat(frames, ignore_index=True)


class PairwiseLogistic:
    """Issue-stratified (conditional) logistic regression fitted on within-issue pairs.

    Each training pair joins a destroyed and a not-destroyed home of the same fire and issue
    time, and the model learns w with w . (z_destroyed - z_other) > 0. Whatever every home
    shares at one issue time (fire size, hours since ignition, the fire's loss rate) cancels
    exactly, which is the comparison the per-issue AUC makes. Each fire carries equal total
    weight, spread equally over its issues with at least one home of each class.

    ``splines=False``: the revision 3 logistic transform (median imputation, log1p of the
    count and distance features, standardisation), linear in the result. ``splines=True``: an
    additive model, each feature mapped to its quantiles and expanded into a cubic B-spline
    basis (6 uniform knots on the quantile scale), so ties and long tails need no care.
    """

    def __init__(self, features: list[str], splines: bool = False, pairs_per_issue: int = 400,
                 C: float = 1.0, seed: int = 0):
        self.features = [f for f in features if f not in ISSUE_LEVEL]  # zero in every pair
        self.splines, self.pairs_per_issue, self.C, self.seed = splines, pairs_per_issue, C, seed

    def _transform(self):
        from sklearn.compose import ColumnTransformer
        from sklearn.impute import SimpleImputer
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import (
            FunctionTransformer,
            QuantileTransformer,
            SplineTransformer,
            StandardScaler,
        )

        from .modeling import LOG_FEATURES, log1p_clip

        if self.splines:
            return make_pipeline(
                SimpleImputer(strategy="median"),
                QuantileTransformer(n_quantiles=200, subsample=200_000, random_state=0),
                SplineTransformer(n_knots=6, degree=3, knots="uniform"), StandardScaler())
        logged = [f for f in self.features if f in LOG_FEATURES]
        plain = [f for f in self.features if f not in LOG_FEATURES]
        log1p = FunctionTransformer(log1p_clip, feature_names_out="one-to-one")
        steps = [("log", make_pipeline(SimpleImputer(strategy="median"), log1p,
                                       StandardScaler()), logged),
                 ("plain", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                  plain)]
        return ColumnTransformer([s for s in steps if s[2]])

    def fit(self, train: pd.DataFrame) -> PairwiseLogistic:
        from sklearn.linear_model import LogisticRegression

        rng = np.random.default_rng(self.seed)
        self.transform = self._transform().fit(train[self.features])
        z = self.transform.transform(train[self.features]).astype(np.float32)
        index = pd.DataFrame({"fire": train["fire"].to_numpy(),
                              "issue": train["issue"].to_numpy(),
                              "y": train["destroyed"].to_numpy().astype(bool)})
        differences, weights = [], []
        for _, part in index.groupby("fire", sort=True):
            groups = []
            for _, rows in part.groupby("issue", sort=True):
                y = rows["y"].to_numpy()
                if y.any() and not y.all():
                    groups.append((rows.index.to_numpy()[y], rows.index.to_numpy()[~y]))
            for positive, negative in groups:
                k = self.pairs_per_issue
                a, b = rng.choice(positive, k), rng.choice(negative, k)
                differences.append(z[a] - z[b])
                weights.append(np.full(k, 1.0 / (len(groups) * k)))
        d = np.vstack(differences)
        w = np.concatenate(weights)
        w = np.r_[w, w] / w.mean()
        self.model = LogisticRegression(C=self.C, fit_intercept=False, max_iter=3000)
        self.model.fit(np.vstack([d, -d]), np.r_[np.ones(len(d)), np.zeros(len(d))],
                       sample_weight=w)
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        """A ranking score (log-odds scale up to an issue constant), not a probability."""
        return self.transform.transform(frame[self.features]) @ self.model.coef_[0]


def fit(learner: str, features: list[str], train: pd.DataFrame, hgb: str = "base",
        monotone: str = "base"):
    """Boosted trees (monotone where given), logistic or pairwise logistic (``pair_lin``,
    ``pair_spl``); returns an object with predict(frame) -> score."""
    from sklearn.ensemble import HistGradientBoostingClassifier

    if learner in ("pair_lin", "pair_spl"):
        return PairwiseLogistic(features, splines=learner == "pair_spl").fit(train)
    weight = train["weight"].to_numpy()
    weight = weight / weight.mean()
    if learner == "hgb":
        signs = MONOTONE[monotone]
        model = HistGradientBoostingClassifier(
            **HGB[hgb], random_state=0, monotonic_cst=[signs.get(f, 0) for f in features])
        model.fit(train[features], train["destroyed"], sample_weight=weight)
    elif learner == "logistic":
        model = make_model("logistic", features)
        model.fit(train[features], train["destroyed"], model__sample_weight=weight)
    else:
        raise ValueError(learner)
    return pooled._Wrapped(model, features)


def issue_rank(frame: pd.DataFrame, column: str) -> pd.Series:
    """Percentile of a score among the rows of the same issue (used to average models)."""
    return frame.groupby("issue")[column].rank(pct=True, method="average")


# --------------------------------------------------------------------------- revision 7
# Fixed at registration (docs/PREREGISTERED_EVALUATION_PROTOCOL.md, revision 7; D046).
DEVELOPMENT_EXTRA = ["mountain"]  # revision 4 test fire, scored once; development data now
SCHEME = "bal_equal"
MEMBERS = {"V7_logistic": ("logistic", "V4", "base", "base"),
           "V7_hgb": ("hgb", "V7", "base", "rel")}
FINAL = "V7_ensemble"  # mean of the two members' probabilities
LABELS = {"V7_logistic": "Revision 7 logistic (class-balanced fires)",
          "V7_hgb": "Revision 7 boosted trees with within-issue ranks (class-balanced fires)",
          "V7_ensemble": "Revision 7 model, average of both"}


def development_fires() -> list[str]:
    """Revision 7 development fires: revision 4's usable fires plus Mountain."""
    return [*pooled.usable_fires(), *DEVELOPMENT_EXTRA]


def score_final(train: pd.DataFrame, frame: pd.DataFrame) -> dict[str, np.ndarray]:
    """Fit the members on pooled ``train`` rows (SCHEME weights) and score ``frame``."""
    out = {name: fit(learner, FEATURES[features], train, hgb, monotone).predict(frame)
           for name, (learner, features, hgb, monotone) in MEMBERS.items()}
    out[FINAL] = (out["V7_logistic"] + out["V7_hgb"]) / 2
    return out


# --------------------------------------------------------------------------- metrics
def extra_metrics(frame: pd.DataFrame, column: str, early_hours: int = 12,
                  share: float = 0.25) -> dict:
    """Metrics beside the registered mean per-issue AUC.

    * destruction-weighted AUC: per-issue AUCs over eligible issues weighted by the destroyed
      homes still ahead at that issue (hours when many homes are about to be lost count more);
    * early AUC: mean per-issue AUC over eligible issues among the fire's first ``early_hours``
      issue times;
    * arrival recall / precision: each home judged on its last forecast before the detected
      fire reached it (the last issue for homes never reached), warning list = the top
      ``share`` of the homes still ahead at that issue (the web app's Compare scorecard).
    """
    out: dict = {}
    issues = pooled.eligible(frame)
    first = set(sorted(frame["issue"].unique())[:early_hours])
    aucs, weights, early = [], [], []
    for issue, part in frame[frame["issue"].isin(issues)].groupby("issue"):
        auc = pooled.weighted_auc(part["destroyed"].to_numpy(), part[column].to_numpy())
        aucs.append(auc)
        weights.append(int(part["destroyed"].sum()))
        if issue in first:
            early.append(auc)
    out["destruction_weighted_auc"] = (float(np.average(aucs, weights=weights))
                                       if aucs else None)
    out["early_auc"] = float(np.mean(early)) if early else None
    ranks = issue_rank(frame, column)
    last = frame.assign(_rank=ranks).sort_values("issue").drop_duplicates("record_id",
                                                                          keep="last")
    y = last["destroyed"].to_numpy().astype(bool)
    warned = (last["_rank"] > 1 - share).to_numpy()
    out["arrival_recall"] = float((y & warned).sum() / max(y.sum(), 1))
    out["arrival_precision"] = float((y & warned).sum() / max(warned.sum(), 1))
    out["arrival_base_rate"] = float(y.mean())
    return out
