"""Stage 1: building-level static baselines on Palisades (development fire only).

1. Replicate the published Farajpoor & Narimani models from their shipped feature table,
   joined to our records by nearest point, under our 937.5 m block folds.
2. Fit the portable static feature set (computable for Eaton too) on the same folds.
Writes reports/active_fire/stage1_static.json.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.model_selection import GroupKFold

from emberestimate.active_fire.dataset import STATIC_FEATURES
from emberestimate.active_fire.modeling import make_model, metrics

DATA = Path("data/active_fire")
REPORT = Path("reports/active_fire")
FARAJPOOR = DATA / "external/farajpoor/structure_features.parquet"
# Farajpoor predictor_sets.py: PRE_FIRE_PREDICTORS (M3) and the logistic pruning list.
M0 = ["elevation_pt", "slope_deg_pt", "northness_pt", "eastness_pt", "tpi300_pt", "tri_pt",
      "dist_wildland_m"]
M1 = M0 + ["ndvi_pre_r0_30", "ndvi_pre_r30_100", "ndvi_pre_r100_300", "ndmi_pre_r0_30",
           "ndmi_pre_r30_100", "ndmi_pre_r100_300", "ndvi_anom_r0_30", "ndvi_anom_r30_100",
           "ndvi_anom_r100_300", "ndmi_anom_r0_30", "ndmi_anom_r30_100", "ndmi_anom_r100_300",
           "lst_pre_r30_100", "lst_pre_r100_300", "canopy_cover_r0_30", "canopy_cover_r30_100",
           "canopy_cover_r100_300", "fuel_wildland_r0_30", "fuel_wildland_r30_100",
           "fuel_wildland_r100_300"]
M2_BUILT = ["nn_building_dist_m", "footprint_area_m2", "bld_count_r30", "bld_count_r100",
            "bld_count_r300", "dist_road_m", "road_len_r300_m_per_km2", "dist_deadend_m",
            "yearbuilt", "assessed_value_log"]
M3 = M1 + M2_BUILT
LOGIT_EXCLUDE = ["tri_pt", "bld_count_r300", "lst_pre_r100_300", "fuel_wildland_r30_100",
                 "canopy_cover_r100_300", "ndvi_pre_r100_300"]
NO_ASSESSOR = [f for f in M3 if f not in ("yearbuilt", "assessed_value_log")]


def oof(frame, features, kind, folds):
    score = np.zeros(len(frame))
    for train, test in folds:
        model = make_model(kind, features).fit(frame.iloc[train][features],
                                               frame.iloc[train]["destroyed"])
        score[test] = model.predict_proba(frame.iloc[test][features])[:, 1]
    return score


def fold_metrics(frame, score, folds):
    per_fold = [metrics(frame.iloc[test]["destroyed"], score[test])["roc_auc"]
                for _, test in folds]
    return metrics(frame["destroyed"], score) | {"fold_auc_mean": float(np.mean(per_fold)),
                                                 "fold_auc_sd": float(np.std(per_fold, ddof=1))}


def main():
    buildings = pd.read_parquet(DATA / "buildings_palisades.parquet")
    published = pd.read_parquet(FARAJPOOR)
    published["assessed_value_log"] = np.log1p(published["assessed_value"])
    distance, index = cKDTree(published[["x", "y"]].to_numpy()).query(
        buildings[["x", "y"]].to_numpy())
    matched = distance <= 5.0
    joined = buildings.copy()
    for column in M3:
        values = published[column].to_numpy()[index]
        joined[f"fj_{column}"] = np.where(matched, values, np.nan)
    agree = (published["destroyed"].to_numpy()[index][matched]
             == buildings["destroyed"].to_numpy()[matched]).mean()
    folds = list(GroupKFold(n_splits=5).split(joined, groups=joined["block"]))
    results = {"buildings": int(len(joined)), "published_rows": int(len(published)),
               "published_residential": int(published["residential"].sum()),
               "matched_within_5m": int(matched.sum()),
               "match_rate": float(matched.mean()),
               "label_agreement_on_matched": float(agree),
               "destroyed_rate": float(joined["destroyed"].mean()),
               "folds": "GroupKFold(5) over 937.5 m blocks", "models": {}}
    subset = joined[matched].reset_index(drop=True)
    sub_folds = list(GroupKFold(n_splits=5).split(subset, groups=subset["block"]))
    specs = {
        "farajpoor_M3_logistic": ([f"fj_{c}" for c in M3 if c not in LOGIT_EXCLUDE], "logistic"),
        "farajpoor_M3_hgb": ([f"fj_{c}" for c in M3], "hgb"),
        "farajpoor_M3_no_assessor_logistic":
            ([f"fj_{c}" for c in NO_ASSESSOR if c not in LOGIT_EXCLUDE], "logistic"),
        "portable_static_logistic_on_matched": (STATIC_FEATURES, "logistic"),
        "portable_static_hgb_on_matched": (STATIC_FEATURES, "hgb"),
    }
    for name, (features, kind) in specs.items():
        score = oof(subset, features, kind, sub_folds)
        results["models"][name] = fold_metrics(subset, score, sub_folds) | {
            "features": len(features), "rows": int(len(subset))}
        print(name, round(results["models"][name]["roc_auc"], 4))
    for kind in ("logistic", "hgb"):
        score = oof(joined, STATIC_FEATURES, kind, folds)
        results["models"][f"portable_static_{kind}_all"] = fold_metrics(joined, score, folds) | {
            "features": len(STATIC_FEATURES), "rows": int(len(joined))}
        print(f"portable_static_{kind}_all",
              round(results["models"][f"portable_static_{kind}_all"]["roc_auc"], 4))
    reference = {"logistic": (0.7558, 0.0924), "hgb": (0.7531, 0.0598)}
    replication = {}
    for kind, (mean, sd) in reference.items():
        ours = results["models"][f"farajpoor_M3_{kind}"]["fold_auc_mean"]
        replication[kind] = {"published_mean": mean, "published_sd": sd, "ours": ours,
                             "within_sd": abs(ours - mean) <= sd}
    results["stage1_gate"] = {"match_rate_ok": results["match_rate"] >= 0.95,
                              "replication": replication,
                              "passed": results["match_rate"] >= 0.95
                              and all(r["within_sd"] for r in replication.values())}
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "stage1_static.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results["stage1_gate"], indent=2))


if __name__ == "__main__":
    main()
