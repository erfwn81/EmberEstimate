"""Read-only hardware diagnostics; failures are reported as observations."""

import importlib.util
import platform
import shutil
import subprocess


def _probe(command: list[str]) -> dict:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False)
        return {"exit_code": result.returncode, "output": (result.stdout + result.stderr).strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"exit_code": None, "output": str(exc)}


def hardware_report(path: str = ".") -> dict:
    disk = shutil.disk_usage(path)
    torch_report = {"installed": False, "version": None, "cuda_build": None,
                    "cuda_available": None, "reason": "PyTorch is not installed"}
    if importlib.util.find_spec("torch"):
        import torch
        available = torch.cuda.is_available()
        torch_report = {"installed": True, "version": torch.__version__,
                        "cuda_build": torch.version.cuda, "cuda_available": available}
        if available:
            torch_report.update(device=torch.cuda.get_device_name(0),
                                vram_bytes=torch.cuda.get_device_properties(0).total_memory)
    modules = _probe(["lsmod"])
    modules["output"] = "\n".join(line for line in modules["output"].splitlines()
                                   if line.startswith(("nvidia", "nouveau")))
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "disk_free_bytes": disk.free,
        "gpu": _probe([
            "nvidia-smi", "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader",
        ]),
        "cuda_driver": _probe(["nvidia-smi"]),
        "pci_devices": _probe(["lspci"]),
        "loaded_gpu_modules": modules,
        "installed_driver_version": _probe(["modinfo", "-F", "version", "nvidia"]),
        "secure_boot": _probe(["mokutil", "--sb-state"]),
        "pytorch": torch_report,
        "note": "Sandbox device access may block NVML. Compare a read-only host check before "
                "diagnosing a driver failure. nvidia-smi CUDA is driver capability, not a toolkit.",
    }
