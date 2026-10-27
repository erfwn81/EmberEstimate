"""Read-only CPU/GPU workload checks; no driver changes or private machine identifiers."""

import argparse
import json
import platform
import subprocess
from pathlib import Path

import torch
import torchvision
from torch.utils.data import DataLoader, TensorDataset


def check():
    report = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "torchvision": torchvision.__version__,
        "torch_cuda_build": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
        "cpu_tensor_test": False,
        "dataloader_test": False,
        "gpu_tests": "not_available",
    }
    x = torch.arange(64, dtype=torch.float32).reshape(8, 8)
    assert torch.isfinite(x @ x.T).all()
    report["cpu_tensor_test"] = True
    loader = DataLoader(
        TensorDataset(torch.randn(8, 8), torch.zeros(8, dtype=torch.long)),
        batch_size=4,
        num_workers=0,
    )
    report["dataloader_test"] = sum(len(a) for a, _ in loader) == 8
    cpu = torch.nn.Linear(8, 2)
    cpu(torch.randn(4, 8)).square().mean().backward()
    report["cpu_forward_backward"] = all(p.grad is not None for p in cpu.parameters())
    if report["cuda_available"]:
        try:
            report["gpu_name"] = torch.cuda.get_device_name(0)
            report["vram_bytes"] = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.reset_peak_memory_stats()
            model = torch.nn.Linear(8, 2).cuda()
            a, target = next(iter(loader))
            optimizer = torch.optim.AdamW(model.parameters())
            scaler = torch.amp.GradScaler("cuda")
            with torch.autocast("cuda", dtype=torch.float16):
                logits = model(a.cuda())
                loss = torch.nn.functional.cross_entropy(logits, target.cuda())
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            torch.cuda.synchronize()
            assert logits.dtype == torch.float16 and torch.isfinite(loss)
            report.update(
                gpu_tests="passed",
                gpu_forward_backward=True,
                mixed_precision=True,
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                peak_reserved_bytes=torch.cuda.max_memory_reserved(),
            )
        except RuntimeError as error:
            report["gpu_tests"] = "failed"
            report["gpu_error"] = str(error).replace(str(Path.home()), "<home>")[:500]
    try:
        report["nvidia_smi"] = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        report["nvidia_smi"] = "unavailable_in_this_execution_context"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/environment/report.json"))
    args = parser.parse_args()
    report = check()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    checks = ("cpu_tensor_test", "dataloader_test", "cpu_forward_backward")
    if not all(report[key] for key in checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
