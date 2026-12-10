"""Print the protocol revision 4 results as markdown tables.

Reads ``reports/active_fire/r4_dins.json`` and ``r4_regional.json`` (written by
``stage_r4.py``) and prints the tables used in docs/ACTIVE_FIRE_RESULTS.md, so the numbers in
the documentation are copied from the reports rather than typed by hand. A missing report or
section is reported as such instead of failing.

    PYTHONPATH=src .venv/bin/python scripts/active_fire/r4_tables.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

LABELS = {
    "R4_lgbm": "Tuned LightGBM, all features (R4-LGBM)",
    "R4_hgb": "Boosted, SD + new features (R4-HGB)",
    "SD_hgb": "Boosted, static + dynamic (SD, revision 3)",
    "S_hgb": "Boosted, static only (S)",
    "distance_rank": "Distance to known fire (unfitted)",
}
ORDER = list(LABELS)
DIFFS = [("R4_lgbm", "**Primary: R4-LGBM − SD**"), ("R4_hgb", "R4-HGB − SD"),
         ("distance_rank", "Distance − SD")]
ABLATION = [("R4_hgb", "All new features"), ("R4_hgb_noF1", "Without F1 vegetation"),
            ("R4_hgb_noF2", "Without F2 neighbours"), ("R4_hgb_noF3", "Without F3 fire geometry")]
POPULATIONS = {"dins": "Inspected", "regional": "Regional"}


def ci(values) -> str:
    return f"[{values[0]:.2f}, {values[1]:.2f}]"


def signed_ci(values) -> str:
    return f"[{values[0]:+.3f}, {values[1]:+.3f}]"


def model_cell(section: dict, column: str) -> tuple[str, str]:
    """(AUC with interval, Recall@10%) for one column, or dashes when it was not scored."""
    model = section["models"].get(column)
    if model is None:
        return "—", "—"
    auc = f"{model['macro_roc_auc']:.3f}"
    interval = section["bootstrap"]["roc_auc_vs_SD_hgb"].get(column)
    if interval:
        auc += f" {ci(interval['ci95'])}"
    return auc, f"{model['macro_recall_at_10pct']:.3f}"


def diff_cell(section: dict, column: str, key: str, metric: str) -> str:
    entry = section["bootstrap"][key].get(f"{column}_minus_SD_hgb")
    if entry is None or column not in section["models"]:
        return "—"
    point = section["models"][column][metric] - section["models"]["SD_hgb"][metric]
    verdict = " ✔" if entry["ci95"][0] > 0 else ""
    return (f"{point:+.3f} {signed_ci(entry['ci95'])} "
            f"(P>0 {entry['share_above_zero']:.2f}){verdict}")


def secondary_cell(entry: dict | None) -> str:
    if not entry:
        return "—"
    verdict = " ✔" if entry["ci95"][0] > 0 else ""
    return (f"{entry['difference']:+.3f} {signed_ci(entry['ci95'])} "
            f"(P>0 {entry['share_above_zero']:.2f}){verdict}")


def results_table(sections: dict, title: str, secondary: dict | None = None) -> list[str]:
    present = {p: s for p, s in sections.items() if s}
    if not present:
        return [f"### {title}", "", "_Not computed yet._", ""]
    header = ["Model"]
    for p in present:
        header += [f"{POPULATIONS[p]}: AUC [95% CI]", f"{POPULATIONS[p]}: Recall@10%"]
    lines = [f"### {title}", "", "| " + " | ".join(header) + " |",
             "|" + "---|" * len(header)]
    for column in ORDER:
        row = [LABELS[column]]
        for section in present.values():
            row += list(model_cell(section, column))
        lines.append("| " + " | ".join(row) + " |")
    for column, label in DIFFS:
        row = [label]
        for section in present.values():
            row += [diff_cell(section, column, "roc_auc_vs_SD_hgb", "macro_roc_auc"),
                    diff_cell(section, column, "recall_at_10pct_vs_SD_hgb",
                              "macro_recall_at_10pct")]
        lines.append("| " + " | ".join(row) + " |")
    if secondary and any(secondary.get(p) for p in present):
        row = ["R4-LGBM − Distance"]
        for p in present:
            entry = (secondary or {}).get(p) or {}
            row += [secondary_cell(entry.get("roc_auc")),
                    secondary_cell(entry.get("recall_at_10pct"))]
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    counts = "; ".join(f"{POPULATIONS[p]} {s['at_risk_rows']:,} rows "
                       f"({s['buildings']:,} buildings, {len(s['eligible_issues'])} eligible "
                       f"issue times)" for p, s in present.items())
    lines += [f"Rows: {counts}. ✔ marks an interval whose lower bound is above zero.", ""]
    return lines


def ablation_table(sections: dict) -> list[str]:
    present = {p: s for p, s in sections.items() if s}
    header = ["R4-HGB variant"]
    for p in present:
        header += [f"{POPULATIONS[p]}: AUC", f"{POPULATIONS[p]}: change vs all"]
    lines = ["### Ablation (revision-3 HGB settings, one family removed at a time)", "",
             "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for column, label in ABLATION:
        row = [label]
        for section in present.values():
            value = section["models"][column]["macro_roc_auc"]
            full = section["models"]["R4_hgb"]["macro_roc_auc"]
            row += [f"{value:.3f}", "—" if column == "R4_hgb" else f"{value - full:+.3f}"]
        lines.append("| " + " | ".join(row) + " |")
    row = ["Revision-3 SD (no new features)"]
    for section in present.values():
        value = section["models"]["SD_hgb"]["macro_roc_auc"]
        row += [f"{value:.3f}", f"{value - section['models']['R4_hgb']['macro_roc_auc']:+.3f}"]
    lines += ["| " + " | ".join(row) + " |", "",
              "A negative change means the family helped (removing it lowered the AUC).", ""]
    return lines


def tuning_table(sections: dict) -> list[str]:
    lines = ["### Tuned settings per outer fold (25 TPE trials, inner GroupKFold(3))", "",
             "| Population | Fold | Inner AUC | Leaves | Learning rate | Trees | Min leaf | "
             "Subsample | Column share | L2 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for population, section in sections.items():
        for fold in (section or {}).get("tuned_per_fold", []):
            p = fold["params"]
            lines.append(
                f"| {POPULATIONS[population]} | {fold['fold']} | {fold['inner_score']:.3f} | "
                f"{p['num_leaves']} | {p['learning_rate']:.3f} | {p['n_estimators']} | "
                f"{p['min_child_samples']} | {p['subsample']:.2f} | "
                f"{p['colsample_bytree']:.2f} | {p['reg_lambda']:.2f} |")
    return lines + [""]


def lead_table(sections: dict) -> list[str]:
    lines = ["### Pooled AUC by hours until the building was inside the detected area", "",
             "| Population | Hours | Rows | R4-LGBM | SD | Distance |", "|---|---|---|---|---|---|"]
    for population, section in sections.items():
        for label, values in (section or {}).get("by_hours_to_arrival", {}).items():
            if "R4_lgbm" not in values:
                lines.append(f"| {POPULATIONS[population]} | {label} | {values['n']:,} | "
                             "one class only | | |")
                continue
            lines.append(
                f"| {POPULATIONS[population]} | {label} | {values['R4_lgbm']['n']:,} | "
                f"{values['R4_lgbm']['roc_auc']:.3f} | {values['SD_hgb']['roc_auc']:.3f} | "
                f"{values['distance_rank']['roc_auc']:.3f} |")
    return lines + [""]


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reports", type=Path, default=Path("reports/active_fire"))
    arguments = parser.parse_args()
    reports, secondary = {}, {}
    for population in POPULATIONS:
        path = arguments.reports / f"r4_{population}.json"
        reports[population] = json.loads(path.read_text()) if path.exists() else {}
        path = arguments.reports / f"r4_{population}_secondary.json"
        secondary[population] = json.loads(path.read_text()) if path.exists() else {}
    for population, report in reports.items():
        settings = report.get("development", {})
        print(f"<!-- {population}: trials {settings.get('trials')}, reps {settings.get('reps')} "
              f"sections {sorted(report)} -->")

    def pick(key):
        return {p: r.get(key) for p, r in reports.items()}

    def pick_secondary(key):
        return {p: r.get(key) for p, r in secondary.items()}

    out = results_table(pick("development"), "Palisades development (out-of-fold)",
                        pick_secondary("development"))
    if any(pick("development").values()):
        out += ablation_table(pick("development"))
        out += tuning_table(pick("development"))
        out += lead_table(pick("development"))
    out += results_table(pick("eaton_second_look"),
                         "Eaton second look (exploratory: trained on all Palisades)",
                         pick_secondary("eaton_second_look"))
    out += results_table(pick("reverse_transfer"),
                         "Reverse transfer (exploratory: trained on Eaton, scored on Palisades)")
    print("\n".join(out))


if __name__ == "__main__":
    main()
