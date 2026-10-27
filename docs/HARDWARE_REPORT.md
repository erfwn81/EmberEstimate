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
