"""Phase 3 counts, registration distributions, confound/leakage checks and QC contact sheets."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.preprocessing import OneHotEncoder

SPLITS = ("train", "val", "test", "buffer")
TIERS = ("tier_A", "tier_B", "review")
LABELS = ("no_damage", "damaged", "destroyed")
AUC_STOP = 0.65
BLOCK_AUC_STOP = 0.60


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def percentiles(values):
    values = [v for v in values if v is not None]
    if not values:
        return "n/a (0 measured)"
    p = np.percentile(values, [10, 25, 50, 75, 90])
    return (f"n={len(values)}; p10 {p[0]:.2f}, p25 {p[1]:.2f}, median {p[2]:.2f}, "
            f"p75 {p[3]:.2f}, p90 {p[4]:.2f} m")


def auc(features, target, seed=0):
    """Out-of-fold AUC of a one-hot logistic model (5-fold stratified, not spatial)."""
    encoded = OneHotEncoder(handle_unknown="ignore").fit_transform(features)
    if encoded.shape[1] <= 1 or len({tuple(row) for row in features}) == 1:
        return 0.5
    folds = StratifiedKFold(5, shuffle=True, random_state=seed)
    model = LogisticRegression(max_iter=2000, C=1.0)
    scores = cross_val_predict(model, encoded, target, cv=folds, method="predict_proba")[:, 1]
    return float(roc_auc_score(target, scores))


def leakage(records):
    records = [r for r in records if r["y_binary"] is not None]  # Eaton: skip Inaccessible
    target = np.array([r["y_binary"] for r in records])
    columns = {"pre_source": [[r["pre_source"]] for r in records],
               "post_source": [[r["post_source"]] for r in records],
               "coarse_confident": [[str(r["coarse_confident"])] for r in records],
               "block_id": [[r["block"]] for r in records],
               "assoc_status": [[r["assoc_status"]] for r in records]}
    results = {name: auc(values, target) for name, values in columns.items()}
    # D024 G3(a): model-visible acquisition metadata only.
    results["G3a_model_visible_metadata"] = auc(
        [[r["pre_source"], r["post_source"], str(r["coarse_confident"])] for r in records],
        target)
    results["pre_source+block_id+assoc_status (context)"] = auc(
        [[r["pre_source"], r["block"], r["assoc_status"]] for r in records], target)
    # D024 G3(b): block-id-only model fitted on train blocks, scored on test blocks.
    train = [r for r in records if r["dataset_split"] == "train"]
    test = [r for r in records if r["dataset_split"] == "test"]
    encoder = OneHotEncoder(handle_unknown="ignore").fit([[r["block"]] for r in train])
    model = LogisticRegression(max_iter=2000).fit(encoder.transform([[r["block"]] for r in train]),
                                                  [r["y_binary"] for r in train])
    scores = model.predict_proba(encoder.transform([[r["block"]] for r in test]))[:, 1]
    results["G3b_block_id_train_to_test"] = float(roc_auc_score(
        [r["y_binary"] for r in test], scores))
    results["test_blocks_also_in_train"] = len({r["block"] for r in test}
                                               & {r["block"] for r in train})
    results["hypothetical_mixed_pre_source"] = auc(
        [["maxar" if r["in_maxar_zone"] else "naip"] for r in records], target)
    return results


def thumbnail(npz, size=150):
    with np.load(npz) as crop:
        images = []
        for key in ("pre", "post"):
            rgb = np.moveaxis(crop[key], 0, -1).copy()
            edge = crop["mask"][0].astype(bool)
            inner = np.zeros_like(edge)
            inner[1:-1, 1:-1] = (edge[1:-1, 1:-1] & edge[:-2, 1:-1] & edge[2:, 1:-1]
                                 & edge[1:-1, :-2] & edge[1:-1, 2:])
            rgb[edge & ~inner] = (255, 0, 0)
            images.append(Image.fromarray(rgb).resize((size, size)))
    return images


def contact_sheet(rows, root, path, title, seed=0, count=40, columns=4):
    rng = np.random.default_rng(seed)
    chosen = [rows[i] for i in sorted(rng.choice(len(rows), min(count, len(rows)),
                                                 replace=False))] if rows else []
    cell_w, cell_h = 310, 175
    lines = max(1, -(-len(chosen) // columns))
    sheet = Image.new("RGB", (columns * cell_w, 30 + lines * cell_h), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((6, 8), f"{title} | n={len(rows)} available, {len(chosen)} shown | pre (left) "
                      "/ post (right), footprint in red", fill="black")
    for i, row in enumerate(chosen):
        x, y = (i % columns) * cell_w, 30 + (i // columns) * cell_h
        pre, post = thumbnail(root / row["pre_image_path"])
        sheet.paste(pre, (x + 2, y + 18))
        sheet.paste(post, (x + 155, y + 18))
        shift = row["coarse_shift_m"] if row["coarse_confident"] else None
        draw.text((x + 2, y + 3), f"#{i} {row['record_id'][10:18]} {row['assoc_status'][:12]} "
                  f"shift={'geo' if shift is None else f'{shift:.1f}m'}", fill="black")
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return [(i, row["record_id"]) for i, row in enumerate(chosen)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--counts", type=Path, default=Path("docs/PHASE3_COUNTS.md"))
    parser.add_argument("--qc", type=Path, default=Path("outputs/phase3/qc"))
    parser.add_argument("--sheet-seed", type=int, default=0,
                        help="random seed for contact-sheet sampling (fresh sheets: new seed)")
    args = parser.parse_args()
    variants = {d.name: json.loads((d / "records.json").read_text())
                for d in sorted(args.dataset.iterdir()) if (d / "records.json").exists()}
    summary = json.loads((args.dataset / "build_summary.json").read_text())
    main_rows = variants["uniform_naip"]
    out = [f"# Phase 3 counts: {main_rows[0]['dataset_version']}", "",
           "Generated by `scripts/report_phase3.py` from the frozen local version. Imagery, "
           "crops and coordinates stay in ignored `data/`. Counts are DINS inspection records.",
           ""]
    split_report = summary["split_report"]
    out += ["## Spatial split", "",
            f"Split unit: {split_report.get('unit', '500 m cell')}; "
            f"{split_report['forced_test_cells']} units overlapping the Maxar "
            f"pre footprint forced to test (Palisades only). Seed {split_report['seed']}, attempt "
            f"{split_report['selected_attempt']} of {split_report['attempts']}; within ±5 "
            f"points: {split_report.get('within_tolerance', True)}. Remaining-unit "
            f"destroyed ratio {split_report['overall_destroyed_ratio']:.3f}; per split "
            + ", ".join(f"{k} {v:.3f}" for k, v in split_report["split_destroyed_ratio"].items())
            + f" (max gap {split_report['max_ratio_gap']:.3f}). "
            f"{split_report['buffer_buildings']} buildings within 50 m of a higher-priority "
            "split moved to the unused `buffer` group.", ""]
    for name, rows in variants.items():
        out += [f"## {name}: split × tier × 3-class label", ""]
        body = []
        for split in SPLITS:
            for tier in TIERS:
                counts = Counter(r["y_3class"] for r in rows
                                 if r["dataset_split"] == split and r["tier"] == tier)
                if counts:
                    body.append([split, tier, *[counts[label] for label in LABELS],
                                 sum(counts.values())])
        out += [table(["split", "tier", *LABELS, "total"], body), ""]
        out += [f"### {name}: split × tier × binary label", ""]
        body = []
        for split in SPLITS:
            for tier in TIERS:
                counts = Counter(r["y_binary"] for r in rows
                                 if r["dataset_split"] == split and r["tier"] == tier)
                if counts:
                    body.append([split, tier, counts[0], counts[1], sum(counts.values())])
        out += [table(["split", "tier", "not destroyed (0)", "destroyed (1)", "total"], body), ""]
    rows = main_rows
    out += ["## uniform_naip: tier × association status", ""]
    statuses = sorted({r["assoc_status"] for r in rows})
    out += [table(["tier", *statuses], [[t, *[sum(r["tier"] == t and r["assoc_status"] == s
                                                  for r in rows) for s in statuses]]
                                        for t in TIERS]), ""]
    out += ["## uniform_naip: tier × structure type", ""]
    types = sorted({r["structure_type_normalized"] for r in rows})
    out += [table(["structure type", *TIERS], [[s, *[sum(r["tier"] == t and
                                                         r["structure_type_normalized"] == s
                                                         for r in rows) for t in TIERS]]
                                               for s in types]), ""]
    out += ["## Post source × pre source × label (all variants)", ""]
    combos = Counter((name, r["pre_source"], r["post_source"], r["y_3class"])
                     for name, vrows in variants.items() for r in vrows)
    out += [table(["variant", "pre_source", "post_source", "label", "n"],
                  [[*k, v] for k, v in sorted(combos.items())]), ""]
    # Coarse alignment (D023 eligibility) and fine registration (diagnostic).
    out += ["## Coarse alignment (gates tiers, D023/D023a)", "",
            "Shift magnitude is not a tier criterion (D023a); tier_A needs a confident, "
            "block-consistent shift (all quadrants within 2 m of the block shift).", ""]
    blocks = summary["block_coarse"]
    pairs = [(b, pair, c) for b, regs in blocks.items() for pair, c in regs.items()]
    for pair_name in sorted({p for _, p, _ in pairs}):
        members = [c for _, p, c in pairs if p == pair_name]
        confident = [c["coarse_shift_m"] for c in members if c["confident"]]
        line = (f"- `{pair_name}`: {len(confident)} / {len(members)} block-pairs confident")
        if confident:
            p50, p90 = np.percentile(confident, [50, 90])
            spreads = [c["quadrant_spread_m"] for c in members
                       if c["confident"] and c.get("quadrant_spread_m") is not None]
            line += (f"; |shift| median {p50:.2f} m, p90 {p90:.2f} m, max {max(confident):.2f} m;"
                     f" > 15 m (`large_shift`): {sum(v > 15 for v in confident)}; quadrant "
                     f"spread ≤ 2 m: {sum(v <= 2 for v in spreads)} / {len(spreads)}")
        out.append(line)
    out.append("")
    for name, vrows in variants.items():
        confident = [r for r in vrows if r["coarse_confident"]]
        shifts = [r["coarse_shift_m"] for r in confident]
        stats = (f"median {np.median(shifts):.2f} m, p90 {np.percentile(shifts, 90):.2f} m"
                 if shifts else "n/a")
        out += [f"{name}: coarse shift applied to {len(confident)} / {len(vrows)} records "
                f"({stats}); the rest use georeference.", ""]
    out += ["## Fine registration diagnostic (does not gate tiers)", "",
            "Urban block: ≥ 100 DINS records (fixed in D023 before results).", ""]
    for name, vrows in variants.items():
        body = []
        for urban in (True, False):
            group = [r for r in vrows if r["urban_block"] == urban]
            if not group:
                continue
            regional = [r["regional_registration"].get("alignment_error_m") for r in group]
            measured = [v for v in regional if v is not None]
            local = [r["local_rms_m"] for r in group if r["local_rms_m"] is not None]
            body.append([name, "urban" if urban else "wildland", len(group),
                         f"{len(measured)} ({100 * len(measured) / len(group):.1f}%)",
                         f"{np.median(measured):.2f}" if measured else "-",
                         sum(r["regional_accepted"] for r in group),
                         f"{len(local)} ({100 * len(local) / len(group):.1f}%)",
                         f"{np.median(local):.2f}" if local else "-",
                         sum(v <= 1.0 for v in local)])
        out += [table(["variant", "blocks", "records", "regional measured", "regional median m",
                       "regional ≤1.2 m", "local 40 m measured", "local median m",
                       "local ≤1.0 m"], body), ""]
    out += ["## Registration detail", ""]
    for name, vrows in variants.items():
        regional = Counter((r["regional_pair"], r["regional_registration"]["alignment_status"])
                           for r in vrows)
        out += [f"### {name}", "",
                "Regional status per building (pair, status): " + "; ".join(
                    f"{p} {s}: {n}" for (p, s), n in sorted(regional.items())), "",
                "Regional held-out RMS (buildings): " + percentiles(
                    [r["regional_registration"].get("alignment_error_m") for r in vrows]), "",
                "Regional accepted (≤ 1.2 m, ≥ 9 ties): "
                f"{sum(r['regional_accepted'] for r in vrows)} / {len(vrows)}", "",
                "Local (40 m window) held-out RMS: " + percentiles(
                    [r["local_rms_m"] for r in vrows]), "",
                "Local status: " + ", ".join(f"{k}: {v}" for k, v in sorted(Counter(
                    r["local_registration"]["alignment_status"] + " (" +
                    r["local_registration"].get("reason", "") + ")" for r in vrows).items())),
                ""]
    blocks = summary["block_registration"]
    block_urban = Counter()
    for r in rows:
        block_urban[r["block"]] = r["urban_block"]
    for urban in (True, False):
        reports = [rep for b, regs in blocks.items() if block_urban.get(b) == urban
                   for rep in regs.values()]
        status = Counter(rep["alignment_status"] for rep in reports)
        out += [f"Per-block fine regional, {'urban' if urban else 'wildland'} block-pairs: "
                + ", ".join(f"{k} {v}" for k, v in sorted(status.items())) + "; RMS "
                + percentiles([rep.get("alignment_error_m") for rep in reports]), ""]
    block_rows = Counter((pair, report["alignment_status"]) for regs in blocks.values()
                         for pair, report in regs.items())
    out += ["Per-block regional registration (block-pair count by status): " + "; ".join(
        f"{p} {s}: {n}" for (p, s), n in sorted(block_rows.items())), "",
        "Per-block regional RMS: " + percentiles(
            [report.get("alignment_error_m") for regs in blocks.values()
             for report in regs.values()]), ""]
    # Leakage / confound check.
    results = leakage(rows)
    out += ["## Confound and leakage check (uniform_naip, y_binary)", "",
            "Out-of-fold AUC of a one-hot logistic regression, 5-fold stratified (non-spatial,"
            " so block_id measures how spatially clustered destruction is).", "",
            table(["features", "AUC"], [[k, f"{v:.3f}"] for k, v in results.items()]), ""]
    g3a = results["G3a_model_visible_metadata"] <= AUC_STOP
    g3b = results["G3b_block_id_train_to_test"] <= BLOCK_AUC_STOP
    stop = not (g3a and g3b)
    out += [f"G3 (D024): (a) model-visible metadata AUC "
            f"{results['G3a_model_visible_metadata']:.3f} (≤ {AUC_STOP}: "
            f"{'pass' if g3a else 'FAIL'}); (b) block-id model train→test AUC "
            f"{results['G3b_block_id_train_to_test']:.3f} (≤ {BLOCK_AUC_STOP}: "
            f"{'pass' if g3b else 'FAIL'}); test blocks also in train: "
            f"{results['test_blocks_also_in_train']}.", ""]
    # Full cross-tab requested by the protocol.
    full = Counter((r["dataset_split"], r["tier"], r["y_3class"], r["structure_type_normalized"],
                    r["assoc_status"], r["pre_source"]) for r in rows)
    out += ["## uniform_naip full cross-tab", "",
            "<details><summary>split × tier × label × structure type × assoc_status × "
            "pre_source (non-zero rows)</summary>", "",
            table(["split", "tier", "label", "structure", "assoc", "pre_source", "n"],
                  [[*k, v] for k, v in sorted(full.items())]), "", "</details>", ""]
    args.counts.write_text("\n".join(out))
    sheets = {}
    root = args.dataset
    for title, tier, label in [("tier_A destroyed", "tier_A", "destroyed"),
                               ("tier_A no_damage", "tier_A", "no_damage"),
                               ("tier_B destroyed", "tier_B", "destroyed"),
                               ("tier_B no_damage", "tier_B", "no_damage")]:
        pool = [r for r in rows if r["tier"] == tier and r["y_3class"] == label]
        name = title.replace(" ", "_")
        sheets[name] = contact_sheet(pool, root, args.qc / f"{name}_seed{args.sheet_seed}.png",
                                     f"uniform_naip {title} (seed {args.sheet_seed})",
                                     seed=args.sheet_seed)
    for name in ("maxar_pre",):
        if name in variants:
            pool = [r for r in variants[name] if r["tier"] == "tier_A"]
            sheets[name + "_tier_A"] = contact_sheet(
                pool, root, args.qc / f"{name}_tier_A_seed{args.sheet_seed}.png",
                "maxar_pre tier_A (all labels)", seed=args.sheet_seed)
    (args.qc / f"contact_sheets_seed{args.sheet_seed}.json").write_text(
        json.dumps(sheets, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    if stop:
        raise SystemExit("G3 failed: see the confound and leakage section")


if __name__ == "__main__":
    main()
