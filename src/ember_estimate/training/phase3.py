"""Phase 3 training and evaluation on a frozen emberestimate-palisades version.

Model selection (early stopping) and temperature scaling use the validation split only.
Each final model is evaluated once on every test set; confidence intervals resample the split
unit (the 937.5 m imagery block, D024), not buildings, because neighbours are not independent.
"""

import argparse
import csv
import hashlib
import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import torch
import yaml
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader

from ..data.phase3 import TASKS, Phase3Dataset, load_records, select
from ..evaluation.calibration import fit_temperature
from ..evaluation.metrics import classification_metrics
from ..models.siamese import DamageClassifier
from .checkpointing import load_checkpoint, save_checkpoint
from .losses import classification_loss
from .reproducibility import seed_everything, seed_worker

RESULT_FIELDS = ["run", "task", "model", "variant", "mode", "backbone", "mask_channel",
                 "domain_bn", "train_tiers",
                 "loss", "jitter_px", "seed", "test_set", "records", "blocks", "best_epoch",
                 "temperature", "macro_f1", "macro_f1_ci_low", "macro_f1_ci_high",
                 "balanced_accuracy", "balanced_accuracy_ci_low", "balanced_accuracy_ci_high",
                 "destroyed_recall", "destroyed_recall_ci_low", "destroyed_recall_ci_high",
                 "destroyed_precision", "auroc", "auroc_ci_low", "auroc_ci_high", "ece",
                 "brier", "confusion_matrix", "params", "train_seconds", "peak_vram_mb"]


def read_config(path):
    path = Path(path)
    config = yaml.safe_load(path.read_text())
    parent = config.pop("extends", None)
    if parent:
        base = read_config(path.parent / parent)
        for key, value in config.items():
            base[key] = base[key] | value if isinstance(value, dict) else value
        return base
    return config


def sqrt_inverse_weights(labels, classes):
    counts = np.bincount(labels, minlength=classes).astype(float)
    weights = np.where(counts > 0, 1 / np.sqrt(np.maximum(counts, 1)), 0.0)
    return torch.tensor(weights / weights[counts > 0].mean(), dtype=torch.float32)


def move(batch, device):
    return {k: v.to(device, non_blocking=True) if isinstance(v, torch.Tensor) else v
            for k, v in batch.items()}


@torch.no_grad()
def predict(model, loader, device, amp):
    model.eval()
    logits, labels, ids = [], [], []
    for batch in loader:
        with torch.autocast(device.type, enabled=amp, dtype=torch.float16):
            output = model(move(batch, device))
        logits.append(output.float().cpu())
        labels.extend(batch["label"].tolist())
        ids.extend(batch["record_id"])
    return torch.cat(logits), np.array(labels), ids


def fast_scores(y, p, destroyed):
    predicted = p.argmax(1)
    classes = p.shape[1]
    f1s, recalls = [], []
    for c in range(classes):
        support, guessed = np.sum(y == c), np.sum(predicted == c)
        tp = np.sum((y == c) & (predicted == c))
        if support:
            f1s.append(2 * tp / (support + guessed))
            recalls.append(tp / support)
    positive = y == destroyed
    scores = {"macro_f1": float(np.mean(f1s)), "balanced_accuracy": float(np.mean(recalls)),
              "destroyed_recall": float(np.mean(predicted[positive] == destroyed))
              if positive.any() else float("nan")}
    scores["auroc"] = (float(roc_auc_score(positive, p[:, destroyed]))
                       if positive.any() and not positive.all() else float("nan"))
    return scores


def unit_of(record):
    return record.get("split_unit_id", record["cell"])


def cell_bootstrap(y, p, cells, destroyed, resamples=1000, seed=0):
    """Percentile 95% CIs from resampling split units (imagery blocks) with replacement."""
    rng = np.random.default_rng(seed)
    unique = np.array(sorted(set(cells)))
    members = {c: np.flatnonzero(np.asarray(cells) == c) for c in unique}
    draws = {k: [] for k in ("macro_f1", "balanced_accuracy", "destroyed_recall", "auroc")}
    for _ in range(resamples):
        index = np.concatenate([members[c] for c in rng.choice(unique, len(unique))])
        for key, value in fast_scores(y[index], p[index], destroyed).items():
            draws[key].append(value)
    return {k: (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5)))
            for k, v in draws.items()}


def build_model(config, device):
    model_config = config["model"]
    model = DamageClassifier(backbone=model_config["backbone"], mode=model_config["mode"],
                             classes=len(TASKS[config["task"]][1]),
                             pretrained=model_config.get("pretrained", True),
                             mask_channel=model_config.get("mask_channel", False),
                             domain_bn=model_config.get("domain_bn", False))
    return model.to(device)


def loader(dataset, config, shuffle, seed):
    return DataLoader(dataset, batch_size=config.get("batch_size", 64), shuffle=shuffle,
                      num_workers=config.get("workers", 4), worker_init_fn=seed_worker,
                      generator=torch.Generator().manual_seed(seed), pin_memory=True,
                      persistent_workers=False)


def train(config, seed, output):
    output.mkdir(parents=True, exist_ok=False)
    seed_everything(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = config.get("amp", True) and device.type == "cuda"
    records, root = load_records(config["dataset"], config.get("variant", "uniform_naip"))
    tiers = config.get("train_tiers", ["tier_A", "tier_B"])
    jitter = config.get("jitter_px", 10)
    train_set = Phase3Dataset(select(records, {"train"}, tiers), root, config["task"],
                              train=True, seed=seed, jitter_px=jitter)
    # Validation uses the same eligibility as training; never the test split.
    val_set = Phase3Dataset(select(records, {"val"}, tiers), root, config["task"])
    classes = len(TASKS[config["task"]][1])
    weights = (sqrt_inverse_weights(np.array(train_set.labels), classes).to(device)
               if config.get("loss", "weighted_ce") in ("weighted_ce", "focal") else None)
    gamma = config.get("focal_gamma", 2.0) if config.get("loss") == "focal" else 0.0
    model = build_model(config, device)
    if config.get("init_checkpoint"):  # fine-tuning starts from a frozen earlier run
        model.load_state_dict(load_checkpoint(config["init_checkpoint"])["model"])
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.get("learning_rate", 3e-4),
                                  weight_decay=config.get("weight_decay", 1e-4))
    epochs = config.get("epochs", 30)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    val_loader = loader(val_set, config, False, seed)
    history, best, stale = [], -1.0, 0
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    for epoch in range(epochs):
        train_set.epoch = epoch
        model.train()
        total, seen = 0.0, 0
        for batch in loader(train_set, config, True, seed + epoch):
            batch = move(batch, device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device.type, enabled=amp, dtype=torch.float16):
                loss = classification_loss(model(batch), batch["label"], weights=weights,
                                           focal_gamma=gamma)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            total += loss.item() * len(batch["label"])
            seen += len(batch["label"])
        scheduler.step()
        logits, labels, _ = predict(model, val_loader, device, amp)
        metrics = classification_metrics(labels, logits.softmax(1).numpy())
        history.append({"epoch": epoch + 1, "train_loss": total / seen,
                        "val_macro_f1": metrics["macro_f1"], "val_nll": metrics["nll"],
                        "val_balanced_accuracy": metrics["balanced_accuracy"],
                        "seconds": time.perf_counter() - started})
        print(f"epoch {epoch + 1}: loss {total / seen:.4f} val macro-F1 "
              f"{metrics['macro_f1']:.4f}", flush=True)
        if metrics["macro_f1"] > best:
            best, stale = metrics["macro_f1"], 0
            save_checkpoint(output / "best.pt", model, optimizer, epoch=epoch + 1,
                            config=config, seed=seed)
        else:
            stale += 1
            if stale >= config.get("patience", 5):
                break
    peak = torch.cuda.max_memory_allocated() / 2**20 if device.type == "cuda" else None
    summary = {"history": history, "best_epoch": max(history, key=lambda h: h["val_macro_f1"])
               ["epoch"], "train_seconds": time.perf_counter() - started,
               "peak_train_vram_mb": peak, "train_records": len(train_set),
               "val_records": len(val_set)}
    (output / "train.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def test_sets(config):
    tiers = {"tier_A", "tier_B"}  # evaluation eligibility is fixed across ablations
    variant = config.get("variant", "uniform_naip")
    records, root = load_records(config["dataset"], variant)
    prefix = config.get("test_prefix")  # e.g. "eaton_test" for an Eaton fine-tune
    if prefix:
        name, west_name = f"{prefix}_{variant}", f"{prefix}_maxar_pre"
    else:
        name = "spatial_test_naip" if variant == "uniform_naip" else f"spatial_test_{variant}"
        west_name = "west_test_maxar_pre"
    sets = {name: (select(records, {"test"}, tiers), root, "pre")}
    west, root_w = load_records(config["dataset"], "maxar_pre")
    sets[west_name] = (select(west, {"test"}, tiers), root_w, "pre")
    for name, path in config.get("extra_test_sets", {}).items():
        extra, root_e = load_records(path, "uniform_naip")
        sets[name] = ([r for r in extra if r["tier"] in tiers], root_e, "pre")
    return sets


def evaluate(config, seed, output):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = config.get("amp", True) and device.type == "cuda"
    model = build_model(config | {"model": config["model"] | {"pretrained": False}}, device)
    state = load_checkpoint(output / "best.pt")
    model.load_state_dict(state["model"])
    records, root = load_records(config["dataset"], config.get("variant", "uniform_naip"))
    tiers = config.get("train_tiers", ["tier_A", "tier_B"])
    val = Phase3Dataset(select(records, {"val"}, tiers), root, config["task"])
    val_logits, val_labels, _ = predict(model, loader(val, config, False, seed), device, amp)
    temperature = fit_temperature(val_logits, val_labels, split="calibration")  # val only
    destroyed = len(TASKS[config["task"]][1]) - 1
    results = {}
    for name, (rows, set_root, pre_key) in test_sets(config).items():
        if not rows:
            continue
        dataset = Phase3Dataset(rows, set_root, config["task"], pre_key=pre_key)
        logits, labels, ids = predict(model, loader(dataset, config, False, seed), device, amp)
        probabilities = (logits / temperature).softmax(1).numpy()
        metrics = classification_metrics(labels, probabilities, severe_classes=[destroyed])
        cells = [unit_of(r) for r in rows]
        intervals = cell_bootstrap(labels, probabilities, cells, destroyed)
        scores = fast_scores(labels, probabilities, destroyed)
        results[name] = {"metrics": metrics, "scores": scores, "ci": intervals,
                         "records": len(rows), "cells": len(set(cells))}
        np.savez_compressed(output / f"predictions_{name}.npz", logits=logits.numpy(),
                            labels=labels, ids=np.array(ids), temperature=temperature)
    (output / "evaluation.json").write_text(json.dumps(
        {"temperature": temperature, "results": results}, indent=2) + "\n")
    return temperature, results


def evaluate_external(run_dir, dataset, variants, results_path):
    """Score a FROZEN run on another event with its own (validation-fitted) temperature.

    Nothing is refitted: weights, temperature and threshold come from the original run.
    Eaton (or any external event) therefore cannot select or calibrate anything.
    """
    run = json.loads((run_dir / "run.json").read_text())
    config, seed = run["config"], run["seed"]
    temperature = json.loads((run_dir / "evaluation.json").read_text())["temperature"]
    summary = json.loads((run_dir / "train.json").read_text())
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = config.get("amp", True) and device.type == "cuda"
    model = build_model(config | {"model": config["model"] | {"pretrained": False}}, device)
    model.load_state_dict(load_checkpoint(run_dir / "best.pt")["model"])
    destroyed = len(TASKS[config["task"]][1]) - 1
    event = Path(dataset).name.split("-")[1]
    results = {}
    for variant in variants:
        records, root = load_records(dataset, variant)
        rows = [r for r in records if r["tier"] in ("tier_A", "tier_B")]
        name = f"{event}_{variant}"
        if (run_dir / f"predictions_{name}.npz").exists():
            print("skip evaluated", run_dir.name, name)
            continue
        set_ = Phase3Dataset(rows, root, config["task"])
        logits, labels, ids = predict(model, loader(set_, config, False, seed), device, amp)
        probabilities = (logits / temperature).softmax(1).numpy()
        metrics = classification_metrics(labels, probabilities, severe_classes=[destroyed])
        units = [unit_of(r) for r in rows]
        results[name] = {"metrics": metrics, "scores": fast_scores(labels, probabilities,
                                                                    destroyed),
                         "ci": cell_bootstrap(labels, probabilities, units, destroyed),
                         "records": len(rows), "cells": len(set(units))}
        np.savez_compressed(run_dir / f"predictions_{name}.npz", logits=logits.numpy(),
                            labels=labels, ids=np.array(ids), temperature=temperature)
    if results:
        params = sum(p.numel() for p in model.parameters())
        append_results(results_path, result_rows(run["run"], config, seed, summary,
                                                 temperature, results, params))
        print(run["run"], {k: round(v["scores"]["macro_f1"], 4) for k, v in results.items()},
              flush=True)


def result_rows(run, config, seed, summary, temperature, results, params):
    rows = []
    for name, result in results.items():
        metrics, ci, scores = result["metrics"], result["ci"], result["scores"]
        destroyed = metrics["per_class"][-1]
        rows.append({
            "run": run, "task": config["task"], "model": config["name"],
            "variant": config.get("variant", "uniform_naip"),
            "domain_bn": config["model"].get("domain_bn", False),
            "mode": config["model"]["mode"], "backbone": config["model"]["backbone"],
            "mask_channel": config["model"].get("mask_channel", False),
            "train_tiers": "+".join(config.get("train_tiers", ["tier_A", "tier_B"])),
            "loss": config.get("loss", "weighted_ce"), "jitter_px": config.get("jitter_px", 10),
            "seed": seed, "test_set": name, "records": result["records"],
            "blocks": result["cells"], "best_epoch": summary.get("best_epoch"),
            "temperature": round(temperature, 4),
            "macro_f1": scores["macro_f1"], "macro_f1_ci_low": ci["macro_f1"][0],
            "macro_f1_ci_high": ci["macro_f1"][1],
            "balanced_accuracy": scores["balanced_accuracy"],
            "balanced_accuracy_ci_low": ci["balanced_accuracy"][0],
            "balanced_accuracy_ci_high": ci["balanced_accuracy"][1],
            "destroyed_recall": scores["destroyed_recall"],
            "destroyed_recall_ci_low": ci["destroyed_recall"][0],
            "destroyed_recall_ci_high": ci["destroyed_recall"][1],
            "destroyed_precision": destroyed["precision"], "auroc": scores["auroc"],
            "auroc_ci_low": ci["auroc"][0], "auroc_ci_high": ci["auroc"][1],
            "ece": metrics["ece"], "brier": metrics["brier_score"],
            "confusion_matrix": json.dumps(metrics["confusion_matrix"]), "params": params,
            "train_seconds": round(summary.get("train_seconds", 0), 1),
            "peak_vram_mb": summary.get("peak_train_vram_mb")})
    return rows


def append_results(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=RESULT_FIELDS)
        if new:
            writer.writeheader()
        writer.writerows(rows)


def baselines(config, results_path):
    """Majority and stratified-random baselines from training labels only."""
    from ..evaluation.baselines import prior_predictions

    records, _ = load_records(config["dataset"], "uniform_naip")
    tiers = config.get("train_tiers", ["tier_A", "tier_B"])
    train_labels = Phase3Dataset(select(records, {"train"}, tiers), ".", config["task"]).labels
    classes = len(TASKS[config["task"]][1])
    destroyed = classes - 1
    for kind in config.get("baseline_kinds", ("majority", "stratified")):
        # The majority baseline is deterministic: one seed is enough.
        for seed in config.get("seeds", [17])[:1] if kind == "majority" else config.get(
                "seeds", [17]):
            results = {}
            for name, (rows, root, _) in test_sets(config).items():
                if not rows:
                    continue
                labels = np.array(Phase3Dataset(rows, root, config["task"]).labels)
                probabilities = prior_predictions(np.array(train_labels), len(labels), classes,
                                                  stratified=kind == "stratified", seed=seed)
                # Constant one-hot outputs: smooth slightly so log-loss/ECE stay finite.
                probabilities = 0.98 * probabilities + 0.02 / classes
                metrics = classification_metrics(labels, probabilities,
                                                 severe_classes=[destroyed])
                cells = [unit_of(r) for r in rows]
                results[name] = {"metrics": metrics, "records": len(rows),
                                 "cells": len(set(cells)),
                                 "scores": fast_scores(labels, probabilities, destroyed),
                                 "ci": cell_bootstrap(labels, probabilities, cells, destroyed)}
            baseline = config | {"name": kind, "model": {"mode": "none", "backbone": "none"}}
            append_results(results_path, result_rows(f"{kind}-{config['task']}-s{seed}",
                                                     baseline, seed, {}, 1.0, results, 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--results", type=Path,
                        default=Path("reports/experiments/phase3_results.csv"))
    parser.add_argument("--baselines", action="store_true")
    parser.add_argument("--baseline-kinds", nargs="+", choices=["majority", "stratified"])
    parser.add_argument("--external", type=Path, help="score frozen runs on this version dir")
    parser.add_argument("--external-variants", nargs="+", default=["uniform_naip", "maxar_pre"])
    parser.add_argument("--runs", nargs="+", type=Path, help="run directories for --external")
    args = parser.parse_args()
    if args.external:
        for run_dir in args.runs:
            evaluate_external(run_dir, args.external, args.external_variants, args.results)
            torch.cuda.empty_cache()
        return
    config = read_config(args.config)
    if args.baselines:
        options = {"seeds": args.seeds} if args.seeds else {}
        if args.baseline_kinds:
            options["baseline_kinds"] = args.baseline_kinds
        baselines(config | options, args.results)
        return
    for seed in args.seeds or config.get("seeds", [17]):
        run = f"{config['name']}-{config['task']}-s{seed}"
        output = Path(config.get("output_root", "outputs/training/phase3")) / run
        if (output / "evaluation.json").exists():
            print("skip finished", run)
            continue
        if output.exists() and not (output / "best.pt").exists():
            raise FileExistsError(f"{output} exists without a checkpoint; inspect it first")
        summary = (json.loads((output / "train.json").read_text())
                   if (output / "train.json").exists() else train(config, seed, output))
        temperature, results = evaluate(config, seed, output)
        params = sum(p.numel() for p in build_model(
            config | {"model": config["model"] | {"pretrained": False}}, "cpu").parameters())
        try:
            commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            commit = "unavailable"
        (output / "run.json").write_text(json.dumps({
            "run": run, "config": config, "seed": seed, "git_commit": commit,
            "date_utc": datetime.now(UTC).isoformat(),
            "dataset_records_sha256": hashlib.sha256(
                (Path(config["dataset"]) / "uniform_naip" / "records.json").read_bytes()
            ).hexdigest()}, indent=2) + "\n")
        append_results(args.results, result_rows(run, config, seed, summary, temperature,
                                                 results, params))
        print(run, {k: round(v["scores"]["macro_f1"], 4) for k, v in results.items()})
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
