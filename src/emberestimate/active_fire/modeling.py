"""Fixed model specifications and metrics of protocol revision 3."""

import numpy as np
import pandas as pd

LOG_FEATURES = ("footprint_area_m2", "nn_building_dist_m", "bld_count_r30", "bld_count_r100",
                "bld_count_r300", "dist_wildland_m")


def log1p_clip(x):
    return np.log1p(np.clip(x, 0, None))


def make_model(kind: str, features: list[str]):
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline, make_pipeline
    from sklearn.preprocessing import FunctionTransformer, StandardScaler

    if kind == "logistic":
        logged = [f for f in features if f in LOG_FEATURES]
        plain = [f for f in features if f not in LOG_FEATURES]
        log1p = FunctionTransformer(log1p_clip, feature_names_out="one-to-one")
        steps = [("log", make_pipeline(SimpleImputer(strategy="median"), log1p,
                                       StandardScaler()), logged),
                 ("plain", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                  plain)]
        prep = ColumnTransformer([s for s in steps if s[2]])
        return Pipeline([("prep", prep), ("model", LogisticRegression(C=1.0, max_iter=2000))])
    if kind == "hgb":
        return HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300,
                                              l2_regularization=1.0, random_state=0)
    raise ValueError(kind)


def recall_at(y, score, fraction=0.10, weight=None) -> float:
    """Share of positives (weighted) among the top ``fraction`` of scores."""
    y, score = np.asarray(y), np.asarray(score)
    weight = np.ones(len(y)) if weight is None else np.asarray(weight, float)
    order = np.argsort(-score, kind="stable")
    cumulative = np.cumsum(weight[order])
    top = order[cumulative <= fraction * weight.sum() + 1e-9]
    positives = float(np.sum(weight * y))
    return float(np.sum(weight[top] * y[top]) / positives) if positives else float("nan")


def calibration_slope(y, p, weight=None) -> float:
    from sklearn.linear_model import LogisticRegression

    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    logit = np.log(p / (1 - p)).reshape(-1, 1)
    model = LogisticRegression(C=1e6, max_iter=1000).fit(logit, y, sample_weight=weight)
    return float(model.coef_[0, 0])


def metrics(y, score, probability=True, weight=None) -> dict:
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

    y = np.asarray(y)
    out = {"n": int(len(y)), "positives": int(np.sum(y)),
           "roc_auc": float(roc_auc_score(y, score, sample_weight=weight)),
           "average_precision": float(average_precision_score(y, score, sample_weight=weight)),
           "recall_at_10pct": recall_at(y, score, 0.10, weight)}
    if probability:
        out["brier"] = float(brier_score_loss(y, score, sample_weight=weight))
        out["calibration_slope"] = calibration_slope(y, score, weight)
        out["mean_predicted"] = float(np.average(score, weights=weight))
        out["observed_rate"] = float(np.average(y, weights=weight))
    return out


def eligible_issues(frame: pd.DataFrame, minimum: int = 50) -> list:
    counts = frame.groupby("issue")["destroyed"].agg(["sum", "count"])
    keep = counts[(counts["sum"] >= minimum) & (counts["count"] - counts["sum"] >= minimum)]
    return list(keep.index)


def per_issue(frame: pd.DataFrame, column: str, issues, probability=True, weight=None):
    rows = []
    for issue in issues:
        part = frame[frame["issue"] == issue]
        w = None if weight is None else weight[part.index]
        rows.append({"issue": issue} | metrics(part["destroyed"], part[column], probability, w))
    return rows


def macro(rows: list[dict], key: str) -> float:
    values = [r[key] for r in rows if key in r and np.isfinite(r[key])]
    return float(np.mean(values)) if values else float("nan")


def block_bootstrap(frame: pd.DataFrame, columns: list[str], issues, reps: int = 1000,
                    seed: int = 0, key: str = "roc_auc") -> dict:
    """Mean-over-issues metric per column under resampling of blocks (same resample for all
    columns), plus paired differences against the first column."""
    from sklearn.metrics import roc_auc_score

    rng = np.random.default_rng(seed)
    blocks = frame["block"].unique()
    block_index = {b: i for i, b in enumerate(blocks)}
    codes = frame["block"].map(block_index).to_numpy()
    issue_masks = [(frame["issue"] == issue).to_numpy() for issue in issues]
    y = frame["destroyed"].to_numpy()
    draws = {c: [] for c in columns}
    for _ in range(reps):
        counts = np.bincount(rng.integers(0, len(blocks), len(blocks)), minlength=len(blocks))
        weight = counts[codes].astype(float)
        for column in columns:
            score = frame[column].to_numpy()
            values = []
            for mask in issue_masks:
                w = weight[mask]
                if w.sum() == 0 or len(np.unique(y[mask][w > 0])) < 2:
                    continue
                if key == "roc_auc":
                    values.append(roc_auc_score(y[mask], score[mask], sample_weight=w))
                else:
                    values.append(recall_at(y[mask], score[mask], 0.10, w))
            draws[column].append(np.mean(values) if values else np.nan)
    out = {}
    for column in columns:
        d = np.array(draws[column])
        out[column] = {"ci95": [float(np.nanpercentile(d, 2.5)),
                                float(np.nanpercentile(d, 97.5))]}
    base = np.array(draws[columns[0]])
    for column in columns[1:]:
        diff = np.array(draws[column]) - base
        out[f"{column}_minus_{columns[0]}"] = {
            "ci95": [float(np.nanpercentile(diff, 2.5)), float(np.nanpercentile(diff, 97.5))],
            "share_above_zero": float(np.nanmean(diff > 0))}
    return out


SCORE_COLUMNS = ["S_logistic", "D_logistic", "SD_logistic", "S_hgb", "SD_hgb", "distance_rank"]
MODEL_SPECS = {"S_logistic": ("S", "logistic"), "D_logistic": ("D", "logistic"),
               "SD_logistic": ("SD", "logistic"), "S_hgb": ("S", "hgb"),
               "SD_hgb": ("SD", "hgb")}
LEAD_BINS = [(-np.inf, 3), (3, 12), (12, np.inf)]


def lead_bins(frame: pd.DataFrame, columns, issues) -> dict:
    """Pooled metrics by hours until the building was first inside the detected fire area."""
    sub = frame[frame["issue"].isin(issues)]
    hours = sub["hours_to_arrival"].fillna(np.inf)
    out = {}
    for lo, hi in LEAD_BINS:
        part = sub[(hours > lo) & (hours <= hi)]
        label = f"{max(lo, 0):g}-{hi:g}h" if np.isfinite(hi) else f">{lo:g}h_or_never"
        if part["destroyed"].nunique() < 2:
            out[label] = {"n": int(len(part)), "positives": int(part["destroyed"].sum())}
            continue
        out[label] = {c: metrics(part["destroyed"], part[c], probability=False)
                      for c in columns}
    return out


def summarise(frame: pd.DataFrame, issues, reps: int = 1000) -> dict:
    """Protocol revision 3 metrics for every score column, with block-bootstrap intervals."""
    probability = {"distance_rank": False}
    table = {}
    for column in SCORE_COLUMNS:
        rows = per_issue(frame, column, issues, probability=probability.get(column, True))
        table[column] = {"macro_roc_auc": macro(rows, "roc_auc"),
                         "macro_average_precision": macro(rows, "average_precision"),
                         "macro_recall_at_10pct": macro(rows, "recall_at_10pct"),
                         "macro_brier": macro(rows, "brier"),
                         "macro_calibration_slope": macro(rows, "calibration_slope"),
                         "per_issue": [{k: (str(v) if k == "issue" else v)
                                        for k, v in r.items()} for r in rows]}
    sub = frame[frame["issue"].isin(issues)]
    pooled = {c: metrics(sub["destroyed"], sub[c], probability=probability.get(c, True))
              for c in SCORE_COLUMNS}
    boot = {
        "roc_auc_vs_S_logistic": block_bootstrap(
            frame, ["S_logistic", "SD_logistic", "D_logistic", "S_hgb", "SD_hgb",
                    "distance_rank"], issues, reps=reps, seed=0),
        "roc_auc_vs_S_hgb": block_bootstrap(
            frame, ["S_hgb", "SD_hgb", "distance_rank"], issues, reps=reps, seed=1),
        "recall_at_10pct_vs_S_logistic": block_bootstrap(
            frame, ["S_logistic", "SD_logistic", "distance_rank"], issues, reps=reps, seed=2,
            key="recall_at_10pct")}
    return {"eligible_issues": [str(i) for i in issues], "at_risk_rows": int(len(frame)),
            "buildings": int(frame["record_id"].nunique()), "models": table,
            "pooled_eligible_rows": pooled, "bootstrap": boot,
            "by_hours_to_arrival": lead_bins(frame, SCORE_COLUMNS, issues)}
