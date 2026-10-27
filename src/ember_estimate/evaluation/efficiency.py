"""Synchronized random-weight architecture benchmarks, independent of predictive accuracy."""

import argparse
import csv
import io
import json
import resource
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from ..data.datasets import BuildingDataset
from ..models.siamese import DamageClassifier
from ..training.engine import move_batch
from ..training.train import read_config


def synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize()


def benchmark(backbone, mode, size, batch_size, amp, device, manifest, repetitions=20, warmup=5):
    if repetitions < 3 or warmup < 1:
        raise ValueError("Repeated timings and warmup are required")
    torch.manual_seed(17)
    torch.set_num_threads(2)
    if device.type == "cuda":
        torch.cuda.empty_cache()
    model = DamageClassifier(backbone, classes=5, mode=mode).to(device).eval()
    dataset = BuildingDataset(manifest, "train", size=size)
    if not dataset.records or not all(row.get("synthetic") for row in dataset.records):
        raise ValueError("Engineering benchmark uses synthetic software inputs only")
    loader = DataLoader(dataset, batch_size=batch_size, drop_last=True, num_workers=0)
    if not len(loader):
        raise ValueError("Not enough synthetic rows for requested batch")
    batch = move_batch(next(iter(loader)), device)
    amp = amp and device.type == "cuda"
    latencies, end_to_end = [], []
    with torch.inference_mode(), torch.autocast(device.type, enabled=amp, dtype=torch.float16):
        for _ in range(warmup):
            model(batch)
        synchronize(device)
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        for _ in range(repetitions):
            synchronize(device)
            start = time.perf_counter()
            model(batch)
            synchronize(device)
            latencies.append((time.perf_counter() - start) * 1000)
        iterator = iter(loader)
        for _ in range(repetitions):
            synchronize(device)
            start = time.perf_counter()
            try:
                loaded = next(iterator)
            except StopIteration:
                iterator = iter(loader)
                loaded = next(iterator)
            model(move_batch(loaded, device))
            synchronize(device)
            end_to_end.append((time.perf_counter() - start) * 1000)
    allocated = torch.cuda.max_memory_allocated() if device.type == "cuda" else None
    reserved = torch.cuda.max_memory_reserved() if device.type == "cuda" else None
    storage = io.BytesIO()
    torch.save(model.state_dict(), storage)
    model.train()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.001)
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    synchronize(device)
    start = time.perf_counter()
    for loaded in loader:
        loaded = move_batch(loaded, device)
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device.type, enabled=amp, dtype=torch.float16):
            loss = torch.nn.functional.cross_entropy(model(loaded), loaded["label"])
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
    synchronize(device)
    epoch_seconds = time.perf_counter() - start
    return {
        "kind": "random_weight_engineering_only",
        "backbone": backbone,
        "mode": mode,
        "image_size": size,
        "batch_size": batch_size,
        "precision": "fp16" if amp else "fp32",
        "repetitions": repetitions,
        "warmup": warmup,
        "seed": 17,
        "parameters": sum(p.numel() for p in model.parameters()),
        "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "state_dict_bytes": storage.tell(),
        "latency_median_ms": float(np.median(latencies)),
        "latency_p10_ms": float(np.quantile(latencies, 0.1)),
        "latency_p90_ms": float(np.quantile(latencies, 0.9)),
        "buildings_per_second": float(batch_size * 1000 / np.median(latencies)),
        "end_to_end_median_ms": float(np.median(end_to_end)),
        "loading_note": "warm-cache PNG reads, resize, normalization, transfer, model",
        "peak_allocated_bytes": allocated,
        "peak_reserved_bytes": reserved,
        "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "synthetic_epoch_seconds": epoch_seconds,
        "synthetic_epoch_records": len(loader) * batch_size,
        "scientific_training_seconds": None,
        "accuracy": None,
        "device": str(device),
        "gpu": torch.cuda.get_device_name(0) if device.type == "cuda" else None,
        "torch": torch.__version__,
        "cuda_runtime": torch.version.cuda,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/eval/efficiency.yaml"))
    args = parser.parse_args()
    config = read_config(args.config)
    destination = Path(config["output"])
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError("Preserve prior benchmark; choose a fresh output")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    rows = []
    for architecture in config["architectures"]:
        for size in config["image_sizes"]:
            for batch in config["batch_sizes"]:
                for amp in [False, True] if device.type == "cuda" else [False]:
                    result = benchmark(
                        **architecture,
                        size=size,
                        batch_size=batch,
                        amp=amp,
                        device=device,
                        manifest=config["manifest"],
                        repetitions=config["repetitions"],
                        warmup=config["warmup"],
                    )
                    rows.append(result)
                    with destination.open("w", newline="") as stream:
                        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                        writer.writeheader()
                        writer.writerows(rows)
                    print(
                        json.dumps(
                            {
                                key: result[key]
                                for key in [
                                    "backbone",
                                    "mode",
                                    "image_size",
                                    "batch_size",
                                    "precision",
                                    "latency_median_ms",
                                ]
                            }
                        ),
                        flush=True,
                    )


if __name__ == "__main__":
    main()
