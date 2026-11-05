"""Synchronized inference benchmarks for the Phase 3 architectures (run with an idle GPU).

Latency does not depend on weight values, so each architecture is built from its config and
timed on fixed random inputs. Loading + preprocessing time is measured separately on real
test crops. Writes reports/experiments/phase3_efficiency.json.
"""

import argparse
import io
import json
import time
from pathlib import Path

import numpy as np
import torch

from ember_estimate.data.phase3 import Phase3Dataset, load_records, select
from ember_estimate.training.phase3 import build_model, read_config

CONFIGS = {
    "post_only_resnet18": "post_only_resnet18", "difference_resnet18": "difference_resnet18",
    "siamese_resnet18_dbn": "siamese_resnet18_dbn",
    "post_only_efficientnet_b0": "post_only_efficientnet_b0",
    "siamese_efficientnet_b0_dbn": "siamese_efficientnet_b0",
    "post_only_mobilenet_v3_small": "post_only_mobilenet_v3_small",
    "siamese_mobilenet_v3_small_dbn": "siamese_mobilenet_v3_small",
    "post_only_resnet18_nomask": "post_only_resnet18_nomask",
    "siamese_resnet18_dbn_nomask": "siamese_resnet18_dbn_nomask",
}


def batch(size, device):
    generator = torch.Generator().manual_seed(17)
    return {"pre": torch.randn(size, 3, 224, 224, generator=generator).to(device),
            "post": torch.randn(size, 3, 224, 224, generator=generator).to(device),
            "mask": (torch.rand(size, 1, 224, 224, generator=generator) > 0.7).float().to(device)}


@torch.no_grad()
def timings(model, size, device, repetitions, warmup, amp):
    inputs = batch(size, device)
    values = []
    for step in range(warmup + repetitions):
        if device.type == "cuda":
            torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.autocast(device.type, enabled=amp, dtype=torch.float16):
            model(inputs)
        if device.type == "cuda":
            torch.cuda.synchronize()
        if step >= warmup:
            values.append((time.perf_counter() - started) * 1000)
    return np.array(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path,
                        default=Path("reports/experiments/phase3_efficiency.json"))
    parser.add_argument("--only", nargs="+", help="benchmark these and merge into --out")
    args = parser.parse_args()
    torch.backends.cudnn.benchmark = True
    gpu = torch.device("cuda")
    results = json.loads(args.out.read_text()) if args.only and args.out.exists() else {}
    for name, config_name in CONFIGS.items():
        if args.only and name not in args.only:
            continue
        config = read_config(Path("configs/train/phase3") / f"{config_name}.yaml")
        config = config | {"model": config["model"] | {"pretrained": False}}
        model = build_model(config, gpu).eval()
        buffer = io.BytesIO()
        torch.save(model.state_dict(), buffer)
        one = timings(model, 1, gpu, 200, 30, True)
        torch.cuda.reset_peak_memory_stats()
        sixty_four = timings(model, 64, gpu, 40, 10, True)
        peak = torch.cuda.max_memory_allocated() / 2**20
        cpu_model = build_model(config, "cpu").eval()
        torch.set_num_threads(4)
        cpu = timings(cpu_model, 1, torch.device("cpu"), 30, 5, False)
        results[name] = {
            "params": sum(p.numel() for p in model.parameters()),
            "state_dict_bytes": buffer.getbuffer().nbytes,
            "gpu_batch1_ms_median": float(np.median(one)),
            "gpu_batch1_ms_p10": float(np.percentile(one, 10)),
            "gpu_batch1_ms_p90": float(np.percentile(one, 90)),
            "gpu_batch64_ms_median": float(np.median(sixty_four)),
            "gpu_throughput_b64": float(64 / (np.median(sixty_four) / 1000)),
            "gpu_peak_mb_b64": peak,
            "cpu_batch1_ms_median": float(np.median(cpu)),
            "precision": "fp16 autocast (GPU), fp32 (CPU, 4 threads)", "image_size": 224}
        print(name, {k: round(v, 2) if isinstance(v, float) else v
                     for k, v in results[name].items()}, flush=True)
        del model, cpu_model
        torch.cuda.empty_cache()
    if args.only:
        args.out.write_text(json.dumps(results, indent=2) + "\n")
        return
    records, root = load_records("data/phase3/emberestimate-palisades-v0.3")
    dataset = Phase3Dataset(select(records, {"test"}, {"tier_A", "tier_B"})[:300], root, "binary")
    loads = []
    for index in range(len(dataset)):
        started = time.perf_counter()
        dataset[index]
        loads.append((time.perf_counter() - started) * 1000)
    results["_data"] = {"load_and_preprocess_ms_per_building_median": float(np.median(loads)),
                        "p90": float(np.percentile(loads, 90)), "samples": len(loads),
                        "device": torch.cuda.get_device_name(0),
                        "torch": torch.__version__}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results["_data"]))


if __name__ == "__main__":
    main()
