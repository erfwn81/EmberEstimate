"""Generate explicitly synthetic diagnostics and engineering reports; real results remain empty."""

import csv
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(".cache/matplotlib").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from ember_estimate.data.datasets import BuildingDataset
from ember_estimate.evaluation.baselines import (
    difference_features,
    fit_difference,
    prior_predictions,
)
from ember_estimate.evaluation.metrics import classification_metrics


def main():
    root = Path("reports")
    experiments = root / "experiments"
    experiments.mkdir(parents=True, exist_ok=True)
    manifest = Path("data/synthetic/smoke-v1/records.json")
    train, test = [BuildingDataset(manifest, split, size=64) for split in ("train", "test")]
    if not all(row.get("synthetic") for row in train.records + test.records):
        raise ValueError("This report command is synthetic-only")
    labels = [row["label_index"] for row in train.records]
    truth = [row["label_index"] for row in test.records]
    outcomes = {}
    for name, stratified in [("majority", False), ("stratified_random", True)]:
        outcomes[name] = classification_metrics(
            truth, prior_predictions(labels, len(test), 5, stratified=stratified)
        )
    difference = fit_difference(train)
    outcomes["simple_difference_logistic"] = classification_metrics(
        truth, difference.predict_proba(difference_features(test))
    )
    for mode in ("paired", "post"):
        result = Path(f"outputs/evaluation/smoke-{mode}/metrics.json")
        if result.exists():
            payload = json.loads(result.read_text())
            if payload["kind"] != "software_smoke_only":
                raise ValueError("Do not mix scientific and synthetic diagnostics")
            outcomes["tiny_" + mode] = payload["metrics"]
    with (experiments / "smoke_baselines.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["kind", "model", "records", "macro_f1", "balanced_accuracy", "brier", "ece"]
        )
        for name, metrics in outcomes.items():
            writer.writerow(
                [
                    "software_smoke_only",
                    name,
                    metrics["records"],
                    metrics["macro_f1"],
                    metrics["balanced_accuracy"],
                    metrics["brier_score"],
                    metrics["ece"],
                ]
            )
    scientific = experiments / "baseline_results.csv"
    if not scientific.exists():
        scientific.write_text(
            "experiment_id,date,git_commit,dataset_version,dataset_checksum,model,"
            "pretrained_source,seed,image_resolution,augmentation,loss,optimizer,"
            "scheduler,batch_size,epochs,best_epoch,training_seconds,validation,"
            "test,gpu_memory,checkpoint,rights_status,notes\n"
        )
    for directory in ("confusion_matrices", "calibration", "error_examples"):
        (root / "figures" / directory).mkdir(parents=True, exist_ok=True)
    for name, metrics in outcomes.items():
        fig, ax = plt.subplots(figsize=(5, 4))
        ax.imshow(metrics["confusion_matrix"], cmap="Oranges")
        ax.set(
            title=f"SYNTHETIC SOFTWARE CHECK: {name}",
            xlabel="Predicted shape class",
            ylabel="Generated shape class",
        )
        fig.tight_layout()
        fig.savefig(root / "figures/confusion_matrices" / (name + ".png"), dpi=150)
        plt.close(fig)
        bins = [row for row in metrics["reliability"] if row["count"]]
        fig, ax = plt.subplots(figsize=(5, 4))
        ax.plot([0, 1], [0, 1], "--", color="gray")
        ax.plot([row["confidence"] for row in bins], [row["accuracy"] for row in bins], "o-")
        ax.set(
            title=f"SYNTHETIC ONLY: {name}",
            xlabel="Uncalibrated probability",
            ylabel="Fictional-label accuracy",
            xlim=(0, 1),
            ylim=(0, 1),
        )
        fig.tight_layout()
        fig.savefig(root / "figures/calibration" / (name + ".png"), dpi=150)
        plt.close(fig)
    benchmark = list(csv.DictReader((root / "efficiency/benchmark.csv").open()))
    selected = [
        row
        for row in benchmark
        if row["image_size"] == "224" and row["batch_size"] == "1" and row["precision"] == "fp32"
    ]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(
        [row["backbone"] + "\n" + row["mode"] for row in selected],
        [float(row["latency_median_ms"]) for row in selected],
        color="#ce6d35",
    )
    ax.set(
        ylabel="Median model-only latency (ms)",
        title="RTX 4070 · random weights · 224 px · batch 1 · FP32",
    )
    fig.tight_layout()
    fig.savefig(root / "figures/engineering_latency.png", dpi=180)
    plt.close(fig)
    for quantity in ("latency", "memory", "parameters"):
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.axis("off")
        ax.text(0.5, 0.55, "Accuracy not yet measured", ha="center", va="center", fontsize=18)
        ax.text(
            0.5,
            0.35,
            "No eligible real training/test dataset.\nNo accuracy-efficiency frontier.",
            ha="center",
            va="center",
            fontsize=12,
        )
        fig.savefig(root / f"figures/accuracy_vs_{quantity}.png", dpi=150)
        plt.close(fig)
    for diagram in ("data_flow", "model_diagram"):
        fig, ax = plt.subplots(figsize=(12, 3))
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.axis("off")
        labels = (
            [
                "Pre/post\nimagery",
                "Footprint +\nofficial label",
                "Measured QC +\nsource rights",
                "Eligible model\n(future real data)",
                "Human review +\nloss scenarios",
            ]
            if diagram == "data_flow"
            else [
                "Pre/post RGB",
                "Shared encoder\ntwo views",
                "Pre, post,\nabsolute difference",
                "Class head +\noptional context",
                "Probabilities +\nreview flags",
            ]
        )
        for index, label in enumerate(labels):
            x = 0.02 + index * 0.2
            ax.add_patch(
                FancyBboxPatch(
                    (x, 0.32),
                    0.15,
                    0.34,
                    boxstyle="round,pad=0.01",
                    facecolor="#f8dfc9",
                    edgecolor="#985321",
                )
            )
            ax.text(x + 0.075, 0.49, label, ha="center", va="center", fontsize=10)
            if index < 4:
                ax.add_patch(
                    FancyArrowPatch(
                        (x + 0.16, 0.49), (x + 0.19, 0.49), arrowstyle="->", mutation_scale=15
                    )
                )
        ax.text(
            0.5,
            0.12,
            "Implemented software architecture; real classifier performance not measured",
            ha="center",
            fontsize=11,
        )
        fig.tight_layout()
        fig.savefig(root / f"figures/{diagram}.png", dpi=180)
        plt.close(fig)
    prediction_path = Path("outputs/evaluation/smoke-paired/predictions.json")
    if prediction_path.exists():
        rows = json.loads(prediction_path.read_text())
        failures = [row for row in rows if row["true_class_index"] != row["predicted_class_index"]]
        gallery = []
        for row in failures[:5]:
            source = next(item for item in test.records if item["record_id"] == row["record_id"])
            from PIL import Image, ImageDraw

            canvas = Image.new("RGB", (384, 235), "white")
            draw = ImageDraw.Draw(canvas)
            draw.text((5, 5), "SYNTHETIC diagnostic; not wildfire performance", fill="black")
            draw.text(
                (5, 18),
                f"shape truth {row['true_class_index']}; predicted {row['predicted_class_index']}",
                fill="black",
            )
            for i, field in enumerate(("pre_image_path", "post_image_path")):
                with Image.open(manifest.parent / source[field]) as image:
                    canvas.paste(image.resize((192, 192)), (i * 192, 35))
            name = "failure-" + row["record_id"] + ".png"
            canvas.save(root / "figures/error_examples" / name)
            gallery.append(
                {
                    "file": name,
                    "kind": "synthetic_misclassification_only",
                    "true": row["true_class_index"],
                    "predicted": row["predicted_class_index"],
                }
            )
        (root / "figures/error_examples/index.json").write_text(
            json.dumps(gallery, indent=2) + "\n"
        )
    print("Scientific baseline rows: 0. Synthetic baseline checks:", len(outcomes))
    print("Engineering benchmark cases:", len(benchmark))


if __name__ == "__main__":
    main()
