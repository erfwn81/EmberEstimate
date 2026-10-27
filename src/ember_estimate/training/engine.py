"""A small gated training engine; no final-test selection or automatic data acceptance."""

import hashlib
import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from ..data.datasets import BuildingDataset
from ..data.samplers import balanced_sampler, class_weights
from ..data.validation import validate_training_records
from ..evaluation.metrics import classification_metrics
from ..models.siamese import DamageClassifier
from .checkpointing import save_checkpoint
from .losses import classification_loss
from .reproducibility import seed_everything, seed_worker


def move_batch(batch, device):
    return {
        key: value.to(device) if isinstance(value, torch.Tensor) else value
        for key, value in batch.items()
    }


@torch.no_grad()
def predict(model, loader, device, amp=False):
    model.eval()
    logits, labels, identifiers = [], [], []
    for batch in loader:
        data = move_batch(batch, device)
        with torch.autocast(device.type, enabled=amp, dtype=torch.float16):
            output = model(data)
        logits.append(output.float().cpu())
        labels.extend(batch["label"].tolist())
        identifiers.extend(batch["record_id"])
    if not logits:
        raise ValueError("Cannot evaluate an empty split")
    return torch.cat(logits), labels, identifiers


def train(config):
    path = Path(config["manifest"])
    records = json.loads(path.read_text())
    gate = validate_training_records(
        records,
        scientific=config.get("scientific", False),
        classes=config["model"]["classes"],
        root=path.parent,
    )
    if config["model"].get("pretrained") and (
        not str(config.get("pretrained_rights_evidence", "")).startswith("https://")
        or config.get("pretrained_rights_status") not in {"permitted", "noncommercial only"}
    ):
        raise ValueError("Pretrained source/rights evidence required before any download")
    if config.get("scientific") and config["model"].get("context_dim"):
        available = [row for row in records if row.get("context")]
        if not available:
            raise ValueError("Context ablation has no observed context features")
        for row in available:
            if row.get("context_rights") not in {"permitted", "noncommercial only"}:
                raise ValueError("Context training rights unresolved")
            if (
                not row.get("context_source_date")
                or not row.get("assessment_cutoff")
                or (row["context_source_date"] > row["assessment_cutoff"])
            ):
                raise ValueError("Context dates must be verified and precede the assessment cutoff")
    if config.get("balanced_sampling") and config.get("class_weighting"):
        raise ValueError("Weighting plus balanced sampling needs a separate registered comparison")
    if config["model"].get("use_mask") and any(not row.get("mask_path") for row in records):
        raise ValueError("Mask ablation needs masks for the same eligible records")
    output = Path(config["output"])
    output.mkdir(parents=True, exist_ok=False)
    seed = config.get("seed", 17)
    seed_everything(seed)
    torch.set_num_threads(config.get("cpu_threads", 2))
    requested = config.get("device", "auto")
    device = torch.device(
        "cuda"
        if requested == "auto" and torch.cuda.is_available()
        else "cpu"
        if requested == "auto"
        else requested
    )
    amp = config.get("amp", True) and device.type == "cuda"
    kwargs = {
        "size": config.get("image_size", 224),
        "seed": seed,
        "context_dim": config["model"].get("context_dim", 0),
    }
    datasets = {
        split: BuildingDataset(path, split, augment=split == "train", **kwargs)
        for split in ("train", "validation")
    }
    labels = [row["label_index"] for row in datasets["train"].records]
    classes = config["model"]["classes"]
    sampler = balanced_sampler(labels, classes, seed) if config.get("balanced_sampling") else None
    generator = torch.Generator().manual_seed(seed)
    loaders = {
        split: DataLoader(
            dataset,
            batch_size=config.get("batch_size", 4),
            shuffle=split == "train" and sampler is None,
            sampler=sampler if split == "train" else None,
            num_workers=config.get("workers", 0),
            worker_init_fn=seed_worker,
            generator=generator,
        )
        for split, dataset in datasets.items()
    }
    model = DamageClassifier(**config["model"]).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.get("learning_rate", 0.001))
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, config.get("epochs", 2))
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    weights = class_weights(labels, classes).to(device) if config.get("class_weighting") else None
    history, best, stale = [], (-1.0, float("-inf")), 0
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    for epoch in range(config.get("epochs", 2)):
        datasets["train"].epoch = epoch
        model.train()
        optimizer.zero_grad(set_to_none=True)
        epoch_start, total_loss = time.perf_counter(), 0.0
        accumulation = config.get("gradient_accumulation", 1)
        if accumulation < 1:
            raise ValueError("Gradient accumulation must be positive")
        for step, batch in enumerate(loaders["train"]):
            batch = move_batch(batch, device)
            group_start = step // accumulation * accumulation
            divisor = min(accumulation, len(loaders["train"]) - group_start)
            with torch.autocast(device.type, enabled=amp, dtype=torch.float16):
                logits = model(batch)
                loss = classification_loss(
                    logits,
                    batch["label"],
                    weights=weights,
                    focal_gamma=config.get("focal_gamma", 0.0),
                )
            scaler.scale(loss / divisor).backward()
            if (step + 1) % accumulation == 0 or step + 1 == len(loaders["train"]):
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)
            total_loss += loss.item() * len(batch["label"])
        logits, truth, _ = predict(model, loaders["validation"], device, amp)
        metrics = classification_metrics(truth, logits.softmax(1).numpy())
        elapsed = time.perf_counter() - epoch_start
        history.append(
            {
                "epoch": epoch + 1,
                "train_loss": total_loss / len(labels),
                "epoch_seconds": elapsed,
                "validation": metrics,
            }
        )
        candidate = (metrics["macro_f1"], -metrics["nll"])
        if candidate > best:
            best, stale = candidate, 0
            save_checkpoint(
                output / "best.pt",
                model,
                optimizer,
                config=config,
                epoch=epoch + 1,
                dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                gate=gate,
                taxonomy=records[0]["taxonomy"],
                protocol_sha256=hashlib.sha256(Path(config["protocol"]).read_bytes()).hexdigest()
                if config.get("protocol")
                else None,
            )
        else:
            stale += 1
        scheduler.step()
        if stale >= config.get("patience", 5):
            break
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
    except (OSError, subprocess.CalledProcessError):
        commit = "unavailable"
        dirty = None
    result = {
        "experiment_kind": "scientific" if gate["scientific"] else "software_smoke_only",
        "date_utc": datetime.now(UTC).isoformat(),
        "dataset_version": config.get("dataset_version", "unverified"),
        "taxonomy": records[0]["taxonomy"],
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rights_status": "synthetic_generated" if not gate["scientific"] else "local_only",
        "gate": gate,
        "git_commit": commit,
        "git_dirty": dirty,
        "implementation_sha256": {
            str(source.relative_to(Path(__file__).resolve().parents[2])): hashlib.sha256(
                source.read_bytes()
            ).hexdigest()
            for source in sorted(Path(__file__).resolve().parents[1].rglob("*.py"))
        },
        "config": config,
        "history": history,
        "best_epoch": max(
            history, key=lambda item: (item["validation"]["macro_f1"], -item["validation"]["nll"])
        )["epoch"],
        "total_seconds": time.perf_counter() - started,
        "peak_allocated_bytes": torch.cuda.max_memory_allocated()
        if device.type == "cuda"
        else None,
        "peak_reserved_bytes": torch.cuda.max_memory_reserved() if device.type == "cuda" else None,
        "test_metrics": None,
        "note": "No final-test tuning; synthetic results do not measure wildfire skill.",
    }
    (output / "run.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result
