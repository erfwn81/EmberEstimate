"""Read-only hardware diagnostics; failures are reported as observations."""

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
        "note": "PCI identity does not establish available VRAM or working CUDA.",
    }
