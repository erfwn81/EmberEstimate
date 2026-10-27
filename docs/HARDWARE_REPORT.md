# Read-only hardware audit

Observed 2026-10-26, within `/home/erfan/Documents/Projects/EmberEstimate`.

| Item | Observation | Consequence |
|---|---|---|
| OS | Linux Erfan-Ubuntu, kernel 7.0.0-38-generic, x86_64 | CPU tooling available |
| Python | 3.14.4 | Initial tools run; future compiled ML/geospatial stack unverified |
| Storage | 480 GB filesystem; 285 GB used; 171 GB available (`df -h`) | Avoid whole-region raster downloads |
| PCI GPU | NVIDIA AD104 GeForce RTX 4070, rev a1 | Identity detected |
| `nvidia-smi` | Cannot communicate with NVIDIA driver; exit 9 | Driver/CUDA support and usable VRAM unknown |
| GPU training | Not attempted | Phase 0 prohibits training |

Do not infer a VRAM measurement from the marketing name. Repeat
`PYTHONPATH=src python3 -m emberestimate doctor` after driver access is restored. The doctor
command does not modify drivers or inspect credentials. Save local diagnostics under outputs/.

Initial package has no runtime dependencies. GPU requirements, mixed precision and safe batch
size must be benchmarked later on the actual working device; no throughput or energy claims exist.

## Phase 2 host verification — correction of the initial diagnosis

The earlier nvidia-smi error occurred inside the restricted execution sandbox. Running the same
read-only query on the host succeeds. It was incorrect to conclude that this proved a broken
driver. No package, module, driver, firmware or Secure Boot configuration was changed.

| Check | Host observation |
|---|---|
| GPU | NVIDIA GeForce RTX 4070, PCI AD104 / 10de:2786 |
| Reported VRAM total | 12,282 MiB |
| Driver | 595.91.07 |
| Driver CUDA capability | 13.2; not proof of a toolkit or compatible PyTorch build |
| Kernel modules | nvidia, nvidia_modeset, nvidia_drm, nvidia_uvm loaded |
| Kernel/installed module version | 595.91.07; installed 595 packages agree |
| Secure Boot | Enabled; signed Canonical module loaded |
| PyTorch in project environment | Not installed |
| PyTorch version/CUDA build/cuda.is_available() | Unavailable because PyTorch is absent |
| Diagnosis/action | Sandbox device-access restriction; host NVML works. No driver repair or reboot proposed |

Raw report: outputs/phase2/hardware-host.json (local/ignored). The doctor now includes module,
driver, Secure Boot and conditional PyTorch diagnostics. GPU training/benchmarking remains
outside Phase 2. CPU preprocessing and tests require no PyTorch.
