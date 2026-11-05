"""Round-2 Phase 3 analysis from saved test predictions (no model is re-run).

Seed means use the same resampled blocks for every seed, so the interval describes the
seed-averaged metric. Paired-vs-post-only differences resample blocks once and score both
models on the same draw. Writes markdown tables and figures; reads only frozen outputs.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

RUNS = Path("outputs/training/phase3")
DATASET = Path("data/phase3/emberestimate-palisades-v0.3")
SEEDS = (17, 23, 42)
TEST_SETS = {"spatial_test_naip": "spatial test",
             "spatial_test_ge01_post": "spatial test (GE01 post)",
             "west_test_maxar_pre": "western edge (Maxar pre)"}
CLASSES = {"binary": ["not destroyed", "destroyed"],
           "3class": ["no_damage", "damaged", "destroyed"]}


def softmax(logits, temperature):
    z = logits / temperature
    z = np.exp(z - z.max(1, keepdims=True))
    return z / z.sum(1, keepdims=True)


def load_predictions(model, task, seed, test_set):
    path = RUNS / f"{model}-{task}-s{seed}" / f"predictions_{test_set}.npz"
    if not path.exists():
        return None
    data = np.load(path)
    return {"ids": data["ids"], "y": data["labels"],
            "p": softmax(data["logits"], float(data["temperature"]))}


def scores(y, p):
    """Macro-F1, balanced accuracy, destroyed recall/precision on one prediction set."""
    predicted, classes = p.argmax(1), p.shape[1]
    f1, recall = [], []
    for c in range(classes):
        support, guessed = np.sum(y == c), np.sum(predicted == c)
        tp = np.sum((y == c) & (predicted == c))
        if support:
            f1.append(2 * tp / (support + guessed))
            recall.append(tp / support)
    destroyed = classes - 1
    tp = np.sum((y == destroyed) & (predicted == destroyed))
    return {"macro_f1": float(np.mean(f1)), "balanced_accuracy": float(np.mean(recall)),
            "destroyed_recall": float(tp / max(1, np.sum(y == destroyed))),
            "destroyed_precision": float(tp / max(1, np.sum(predicted == destroyed)))}


def blocks_for(ids, records):
    return np.array([records[str(i)]["split_unit_id"] for i in ids])


def draws(blocks, resamples, seed=0):
    rng = np.random.default_rng(seed)
    unique = np.array(sorted(set(blocks)))
    members = {b: np.flatnonzero(blocks == b) for b in unique}
    for _ in range(resamples):
        yield np.concatenate([members[b] for b in rng.choice(unique, len(unique))])


def seed_summary(model, task, test_set, records, resamples):
    preds = [load_predictions(model, task, s, test_set) for s in SEEDS]
    preds = [p for p in preds if p is not None]
    if not preds:
        return None
    order = np.argsort(preds[0]["ids"])
    for p in preds:  # align every seed on the same record order
        index = np.argsort(p["ids"])
        if not np.array_equal(p["ids"][index], preds[0]["ids"][order]):
            raise ValueError("Seeds were evaluated on different records")
        p["ids"], p["y"], p["p"] = p["ids"][index], p["y"][index], p["p"][index]
    per_seed = [scores(p["y"], p["p"]) for p in preds]
    blocks = blocks_for(preds[0]["ids"], records)
    boot = defaultdict(list)
    for index in draws(blocks, resamples):
        values = [scores(p["y"][index], p["p"][index]) for p in preds]
        for key in values[0]:
            boot[key].append(np.mean([v[key] for v in values]))
    summary = {"seeds": len(preds), "records": len(preds[0]["y"]),
               "blocks": len(set(blocks))}
    for key in per_seed[0]:
        values = [s[key] for s in per_seed]
        summary[key] = (float(np.mean(values)), float(np.std(values)),
                        *np.percentile(boot[key], [2.5, 97.5]).tolist())
    return summary, preds


def paired_difference(model_a, model_b, task, test_set, records, resamples):
    """macro-F1(a) - macro-F1(b), per seed and pooled over seeds, on shared block draws."""
    out = {}
    pairs = []
    for seed in SEEDS:
        a, b = (load_predictions(m, task, seed, test_set) for m in (model_a, model_b))
        if a is None or b is None:
            continue
        ia, ib = np.argsort(a["ids"]), np.argsort(b["ids"])
        if not np.array_equal(a["ids"][ia], b["ids"][ib]):
            raise ValueError("Models were evaluated on different records")
        pairs.append((seed, a["y"][ia], a["p"][ia], b["p"][ib], a["ids"][ia]))
    if not pairs:
        return out
    blocks = blocks_for(pairs[0][4], records)
    boot = defaultdict(list)
    for index in draws(blocks, resamples, seed=1):
        diffs = []
        for seed, y, pa, pb, _ in pairs:
            d = scores(y[index], pa[index])["macro_f1"] - scores(y[index], pb[index])["macro_f1"]
            boot[seed].append(d)
            diffs.append(d)
        boot["pooled"].append(np.mean(diffs))
    for seed, y, pa, pb, _ in pairs:
        point = scores(y, pa)["macro_f1"] - scores(y, pb)["macro_f1"]
        out[seed] = (point, *np.percentile(boot[seed], [2.5, 97.5]).tolist())
    pooled = np.mean([out[s][0] for s in out])
    out["pooled"] = (float(pooled), *np.percentile(boot["pooled"], [2.5, 97.5]).tolist())
    return out


def fmt(value, digits=3):
    mean, std, low, high = value
    return f"{mean:.{digits}f} ± {std:.{digits}f} [{low:.{digits}f}, {high:.{digits}f}]"


def val_best(model, task):
    values = []
    for seed in SEEDS:
        path = RUNS / f"{model}-{task}-s{seed}" / "train.json"
        if path.exists():
            values.append(max(h["val_macro_f1"] for h in json.loads(path.read_text())["history"]))
    return (float(np.mean(values)), float(np.std(values)), len(values)) if values else None


def summary_table(models, task, records, resamples, title, efficiency=None):
    lines = [f"### {title}", ""]
    header = ("| model | val macro-F1 (mean ± sd) | test set | n / blocks | macro-F1 mean ± sd "
              "[block CI of seed mean] | destroyed recall | destroyed precision | balanced acc. |")
    lines += [header, "|" + "---|" * 8]
    results = {}
    for model in models:
        val = val_best(model, task)
        for test_set, label in TEST_SETS.items():
            summary = seed_summary(model, task, test_set, records, resamples)
            if summary is None:
                continue
            s, _ = summary
            results[(model, test_set)] = s
            lines.append(
                f"| {model} | {val[0]:.4f} ± {val[1]:.4f} (n={val[2]}) | {label} | "
                f"{s['records']} / {s['blocks']} | {fmt(s['macro_f1'])} | "
                f"{fmt(s['destroyed_recall'])} | {s['destroyed_precision'][0]:.3f} | "
                f"{s['balanced_accuracy'][0]:.3f} |")
    return lines + [""], results


def per_class_table(model, task, test_set, records):
    preds = [load_predictions(model, task, s, test_set) for s in SEEDS]
    preds = [p for p in preds if p is not None]
    if not preds:
        return [], None
    names = CLASSES[task]
    rows, confusion = [], np.zeros((len(names), len(names)), int)
    for p in preds:
        predicted = p["p"].argmax(1)
        np.add.at(confusion, (p["y"], predicted), 1)
    for c, name in enumerate(names):
        precision = [np.sum((p["y"] == c) & (p["p"].argmax(1) == c)) /
                     max(1, np.sum(p["p"].argmax(1) == c)) for p in preds]
        recall = [np.sum((p["y"] == c) & (p["p"].argmax(1) == c)) / max(1, np.sum(p["y"] == c))
                  for p in preds]
        rows.append(f"| {model} | {TEST_SETS[test_set]} | {name} | {np.sum(preds[0]['y'] == c)}"
                    f" | {np.mean(precision):.3f} ± {np.std(precision):.3f} | "
                    f"{np.mean(recall):.3f} ± {np.std(recall):.3f} |")
    return rows, confusion


def breakdown(model, task, test_set, records, field):
    preds = [load_predictions(model, task, s, test_set) for s in SEEDS]
    preds = [p for p in preds if p is not None]
    groups = defaultdict(list)
    for i, identifier in enumerate(preds[0]["ids"]):
        groups[records[str(identifier)][field]].append(i)
    lines = []
    for group, index in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        index = np.array(index)
        values = [scores(p["y"][index], p["p"][index]) for p in preds]
        destroyed = int(np.sum(preds[0]["y"][index] == preds[0]["p"].shape[1] - 1))
        f1 = np.mean([v["macro_f1"] for v in values])
        recall = np.mean([v["destroyed_recall"] for v in values]) if destroyed else float("nan")
        lines.append(f"| {model} | {field} | {group} | {len(index)} | {destroyed} | {f1:.3f} | "
                     f"{recall:.3f} |")
    return lines


def figures(out_dir, records, efficiency, accuracy):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for model, task in [("post_only_resnet18", "binary"), ("siamese_resnet18_dbn", "binary"),
                        ("post_only_resnet18", "3class"), ("siamese_resnet18_dbn", "3class")]:
        _, confusion = per_class_table(model, task, "spatial_test_naip", records)
        if confusion is None:
            continue
        names = CLASSES[task]
        normalized = confusion / confusion.sum(1, keepdims=True)
        fig, ax = plt.subplots(figsize=(3.6, 3.2))
        ax.imshow(normalized, cmap="Blues", vmin=0, vmax=1)
        for (i, j), value in np.ndenumerate(confusion):
            ax.text(j, i, f"{value}\n{normalized[i, j]:.2f}", ha="center", va="center",
                    fontsize=7, color="white" if normalized[i, j] > 0.6 else "black")
        ax.set_xticks(range(len(names)), names, fontsize=7, rotation=20)
        ax.set_yticks(range(len(names)), names, fontsize=7)
        ax.set_xlabel("predicted (3 seeds summed)", fontsize=8)
        ax.set_ylabel("DINS label", fontsize=8)
        ax.set_title(f"{model} {task}, spatial test", fontsize=8)
        fig.tight_layout()
        path = out_dir / f"confusion_{model}_{task}.png"
        fig.savefig(path, dpi=200)
        plt.close(fig)
        made.append(path)
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.plot([0, 1], [0, 1], color="0.6", lw=0.8, ls="--")
    for model in ("post_only_resnet18", "difference_resnet18", "siamese_resnet18_dbn"):
        preds = [load_predictions(model, "binary", s, "spatial_test_naip") for s in SEEDS]
        preds = [p for p in preds if p is not None]
        if not preds:
            continue
        p = np.concatenate([q["p"][:, 1] for q in preds])
        y = np.concatenate([q["y"] for q in preds])
        edges = np.linspace(0, 1, 16)
        index = np.clip(np.digitize(p, edges) - 1, 0, 14)
        xs = [p[index == b].mean() for b in range(15) if np.any(index == b)]
        ys = [y[index == b].mean() for b in range(15) if np.any(index == b)]
        ax.plot(xs, ys, marker="o", ms=3, label=model)
    ax.set_xlabel("predicted P(destroyed), temperature-scaled on val", fontsize=8)
    ax.set_ylabel("observed destroyed fraction", fontsize=8)
    ax.set_title("Reliability, spatial test, 3 seeds pooled", fontsize=8)
    ax.legend(fontsize=7)
    fig.tight_layout()
    path = out_dir / "reliability_binary_spatial.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    made.append(path)
    if efficiency and accuracy:
        fig, ax = plt.subplots(figsize=(4.6, 3.4))
        for name, values in accuracy.items():
            if name not in efficiency:
                continue
            latency = efficiency[name]["gpu_batch1_ms_median"]
            ax.errorbar(latency, values[0], yerr=values[1], fmt="o", ms=4, capsize=2)
            ax.annotate(name.replace("_dbn", ""), (latency, values[0]), fontsize=6,
                        xytext=(3, 3), textcoords="offset points")
        ax.set_xlabel("GPU batch-1 latency, median ms (RTX 4070, fp16)", fontsize=8)
        ax.set_ylabel("spatial test macro-F1 (mean ± sd, 3 seeds)", fontsize=8)
        ax.set_title("Accuracy vs latency, binary", fontsize=8)
        fig.tight_layout()
        path = out_dir / "accuracy_vs_latency_binary.png"
        fig.savefig(path, dpi=200)
        plt.close(fig)
        made.append(path)
    return made


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resamples", type=int, default=1000)
    parser.add_argument("--out", type=Path, default=Path("reports/experiments/phase3_round2.md"))
    parser.add_argument("--figures", type=Path, default=Path("reports/figures/phase3"))
    parser.add_argument("--efficiency", type=Path,
                        default=Path("reports/experiments/phase3_efficiency.json"))
    args = parser.parse_args()
    records = {r["record_id"]: r for v in ("uniform_naip", "ge01_post", "maxar_pre")
               for r in json.loads((DATASET / v / "records.json").read_text())}
    out = ["# Phase 3 round 2 (generated by scripts/report_phase3_r2.py)", ""]
    main_models = ["post_only_resnet18", "difference_resnet18", "siamese_resnet18_dbn"]
    lines, main_results = summary_table(main_models, "binary", records, args.resamples,
                                        "Main binary models, 3 seeds")
    out += lines
    out += ["### Paired (Siamese domain-BN) minus post-only, macro-F1", "",
            "| test set | seed | difference | 95% CI (shared block draws) |", "|---|---|---|---|"]
    verdicts = {}
    for test_set, label in TEST_SETS.items():
        diff = paired_difference("siamese_resnet18_dbn", "post_only_resnet18", "binary",
                                 test_set, records, args.resamples)
        for seed, (point, low, high) in diff.items():
            out.append(f"| {label} | {seed} | {point:+.4f} | [{low:+.4f}, {high:+.4f}] |")
        if "pooled" in diff:
            verdicts[label] = diff["pooled"]
    out.append("")
    for label, (point, low, high) in verdicts.items():
        verdict = ("paired better" if low > 0 else "post-only better" if high < 0 else
                   "no detectable difference (CI includes 0)")
        out.append(f"- {label}: pooled {point:+.4f} [{low:+.4f}, {high:+.4f}] → {verdict}.")
    out.append("")
    lines, _ = summary_table(["post_only_resnet18", "siamese_resnet18_dbn"], "3class", records,
                             args.resamples, "3-class models, 3 seeds")
    out += lines
    out += ["| model | test set | class | support | precision (mean ± sd) | recall (mean ± sd) |",
            "|---|---|---|---|---|---|"]
    for model in ("post_only_resnet18", "siamese_resnet18_dbn"):
        for test_set in TEST_SETS:
            rows, confusion = per_class_table(model, "3class", test_set, records)
            out += rows
    out.append("")
    for model in ("post_only_resnet18", "siamese_resnet18_dbn"):
        _, confusion = per_class_table(model, "3class", "spatial_test_naip", records)
        if confusion is not None:
            out.append(f"Confusion, {model} 3-class spatial test, 3 seeds summed (rows DINS "
                       f"no_damage/damaged/destroyed): {confusion.tolist()}")
    out.append("")
    efficiency = (json.loads(args.efficiency.read_text()) if args.efficiency.exists() else {})
    efficient = ["post_only_resnet18", "siamese_resnet18_dbn", "post_only_efficientnet_b0",
                 "siamese_efficientnet_b0_dbn", "post_only_mobilenet_v3_small",
                 "siamese_mobilenet_v3_small_dbn"]
    lines, eff_results = summary_table(efficient, "binary", records, args.resamples,
                                       "Backbones, binary, 3 seeds")
    out += lines
    accuracy = {m: eff_results[(m, "spatial_test_naip")]["macro_f1"][:2]
                for m in efficient if (m, "spatial_test_naip") in eff_results}
    if efficiency:
        out += ["| model | params (M) | GPU batch-1 ms (median, p10–p90) | GPU batch-64 ms | "
                "throughput img/s (b64) | peak VRAM MB (b64) | CPU batch-1 ms | spatial "
                "macro-F1 |", "|" + "---|" * 8]
        for model in efficient + ["difference_resnet18"]:
            e = efficiency.get(model)
            if not e:
                continue
            acc = accuracy.get(model)
            out.append(f"| {model} | {e['params'] / 1e6:.2f} | {e['gpu_batch1_ms_median']:.2f} "
                       f"({e['gpu_batch1_ms_p10']:.2f}–{e['gpu_batch1_ms_p90']:.2f}) | "
                       f"{e['gpu_batch64_ms_median']:.1f} | {e['gpu_throughput_b64']:.0f} | "
                       f"{e['gpu_peak_mb_b64']:.0f} | {e['cpu_batch1_ms_median']:.1f} | "
                       + (f"{acc[0]:.4f} ± {acc[1]:.4f} |" if acc else "– |"))
        out.append("")
    ge01, _ = summary_table(["post_only_resnet18", "post_only_resnet18_ge01",
                             "siamese_resnet18_dbn", "siamese_resnet18_dbn_ge01"], "binary",
                            records, args.resamples, "GE01-post variant vs main (WV03-first)")
    out += ge01
    out += ["Note: GE01 rows use their own variant's spatial test crops "
            "(`spatial_test_ge01_post`, same buildings, GE01 post) and are listed in the CSV; "
            "the comparison above is made on validation macro-F1.", ""]
    ablations = ["siamese_resnet18_dbn", "siamese_resnet18_dbn_nomask",
                 "siamese_resnet18_dbn_tierA",
                 "siamese_resnet18_dbn_focal", "siamese_resnet18_dbn_nojitter",
                 "post_only_resnet18", "post_only_resnet18_nomask"]
    lines, _ = summary_table(ablations, "binary", records, args.resamples,
                             "Ablations, binary, 3 seeds (one factor each)")
    out += lines
    out += ["### Breakdown by structure type and tier (spatial test, 3-seed mean)", "",
            "| model | field | group | n | destroyed | macro-F1 | destroyed recall |",
            "|---|---|---|---|---|---|---|"]
    for model in ("post_only_resnet18", "siamese_resnet18_dbn"):
        for field in ("structure_type_normalized", "tier"):
            out += breakdown(model, "binary", "spatial_test_naip", records, field)
    out.append("")
    made = figures(args.figures, records, efficiency, accuracy)
    out += ["Figures: " + ", ".join(f"`{p}`" for p in made), ""]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
