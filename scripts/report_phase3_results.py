"""Phase 3 results tables and error galleries from reports/experiments/phase3_results.csv."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

TEST_SETS = {"spatial_test_naip": "Spatial test (NAIP pre)",
             "west_test_maxar_pre": "Western-edge test (Maxar pre)"}


def fmt(row, key):
    value = row.get(key)
    if value in (None, "", "nan"):
        return "–"
    low, high = row.get(f"{key}_ci_low"), row.get(f"{key}_ci_high")
    text = f"{float(value):.3f}"
    if low not in (None, "", "nan") and high not in (None, "", "nan"):
        text += f" [{float(low):.3f}, {float(high):.3f}]"
    return text


def table(rows, task):
    lines = []
    for test_set, title in TEST_SETS.items():
        subset = [r for r in rows if r["task"] == task and r["test_set"] == test_set]
        if not subset:
            continue
        n, blocks = subset[0]["records"], subset[0]["blocks"]
        lines += [f"### {title} — n = {n} buildings in {blocks} blocks (CIs resample blocks)", "",
                  "| model | seed | macro-F1 [95% CI] | balanced acc. [CI] | destroyed recall [CI]"
                  " | destroyed precision | AUROC [CI] | ECE | Brier | T | best epoch | "
                  "train min |", "|" + "---|" * 12]
        for r in subset:
            minutes = f"{float(r['train_seconds']) / 60:.1f}" if r["train_seconds"] else "–"
            precision = (f"{float(r['destroyed_precision']):.3f}"
                         if r["destroyed_precision"] not in ("", "None") else "–")
            lines.append(
                f"| {r['model']} | {r['seed']} | {fmt(r, 'macro_f1')} | "
                f"{fmt(r, 'balanced_accuracy')} | {fmt(r, 'destroyed_recall')} | {precision} | "
                f"{fmt(r, 'auroc')} | {float(r['ece']):.3f} | {float(r['brier']):.3f} | "
                f"{r['temperature']} | {r['best_epoch'] or '–'} | {minutes} |")
        lines.append("")
    return lines


def gallery(run_dir, dataset, test_set, kind, count, path, seed=0):
    """Worst false negatives (destroyed, lowest p) or false positives (not destroyed, highest p)."""
    data = np.load(run_dir / f"predictions_{test_set}.npz")
    logits, labels, ids = data["logits"], data["labels"], data["ids"]
    probabilities = np.exp(logits / data["temperature"])
    probabilities = probabilities[:, -1] / probabilities.sum(1)
    destroyed = logits.shape[1] - 1
    if kind == "fn":
        candidates = np.flatnonzero((labels == destroyed) & (probabilities < 0.5))
        order = candidates[np.argsort(probabilities[candidates])]
    else:
        candidates = np.flatnonzero((labels != destroyed) & (probabilities >= 0.5))
        order = candidates[np.argsort(-probabilities[candidates])]
    chosen = order[:count]
    variant = "maxar_pre" if "maxar" in test_set else "uniform_naip"
    records = {r["record_id"]: r for r in json.loads(
        (dataset / variant / "records.json").read_text())}
    columns, cell_w, cell_h = 4, 310, 175
    sheet = Image.new("RGB", (columns * cell_w, 30 + max(1, -(-len(chosen) // columns)) * cell_h),
                      "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((6, 8), f"{run_dir.name} {test_set} worst {kind.upper()} ({len(candidates)} total)"
                      " | pre (left) / post (right), footprint red", fill="black")
    listing = []
    for i, index in enumerate(chosen):
        record = records[str(ids[index])]
        with np.load(dataset / record["pre_image_path"]) as crop:
            tiles = []
            for key in ("pre", "post"):
                rgb = np.moveaxis(crop[key], 0, -1).copy()
                mask = crop["mask"][0].astype(bool)
                inner = np.zeros_like(mask)
                inner[1:-1, 1:-1] = (mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1]
                                     & mask[1:-1, :-2] & mask[1:-1, 2:])
                rgb[mask & ~inner] = (255, 0, 0)
                tiles.append(Image.fromarray(rgb).resize((150, 150)))
        x, y = (i % columns) * cell_w, 30 + (i // columns) * cell_h
        sheet.paste(tiles[0], (x + 2, y + 18))
        sheet.paste(tiles[1], (x + 155, y + 18))
        draw.text((x + 2, y + 3), f"#{i} p={probabilities[index]:.2f} "
                  f"{record['damage_label_original'][:12]} {record['tier']}", fill="black")
        listing.append({"index": i, "record_id": record["record_id"],
                        "p_destroyed": float(probabilities[index]),
                        "damage": record["damage_label_original"], "tier": record["tier"],
                        "structure": record["structure_type_normalized"],
                        "assoc_status": record["assoc_status"],
                        "post_source": record["post_source"],
                        "coarse_confident": record["coarse_confident"]})
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    path.with_suffix(".json").write_text(json.dumps(listing, indent=2) + "\n")
    return listing, len(candidates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path,
                        default=Path("reports/experiments/phase3_results.csv"))
    parser.add_argument("--task", default="binary")
    parser.add_argument("--table-out", type=Path)
    parser.add_argument("--gallery-run", type=Path, help="run directory for the error gallery")
    parser.add_argument("--dataset", type=Path,
                        default=Path("data/phase3/emberestimate-palisades-v0.2"))
    parser.add_argument("--gallery-out", type=Path, default=Path("outputs/phase3/errors"))
    parser.add_argument("--count", type=int, default=30)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.results.open()))
    lines = table(rows, args.task)
    text = "\n".join(lines)
    if args.table_out:
        args.table_out.write_text(text + "\n")
    print(text)
    if args.gallery_run:
        for kind in ("fn", "fp"):
            path = args.gallery_out / f"{args.gallery_run.name}_spatial_{kind}.png"
            listing, total = gallery(args.gallery_run, args.dataset, "spatial_test_naip", kind,
                                     args.count, path)
            print(kind, total, "total;", path)


if __name__ == "__main__":
    main()
