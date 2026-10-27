# Verified project training environment

Python 3.14.4, torch 2.14.1+cu130, torchvision 0.29.1+cu130, bundled CUDA runtime 13.0.
The [official wheel index](https://download.pytorch.org/whl/cu130) supplied cp314 Linux wheels;
the [official installer guidance](https://pytorch.org/get-started/locally/) recommends binary
wheels and a compatible Python version. Packages were installed inside the project .venv.
The CUDA runtime's pip metapackage name includes cuda-toolkit; no system toolkit, driver,
sudo command or global CUDA configuration was installed or changed.

Host check: CUDA available, NVIDIA GeForce RTX 4070, 12,449,021,952 bytes reported by PyTorch,
driver 595.91.07 / nvidia-smi 12,282 MiB. CPU matrix multiplication and forward/backward,
data-loader iteration, GPU forward/backward/optimizer, FP16 autocast and GradScaler passed.
The small GPU check peaked at 17,047,552 allocated / 23,068,672 reserved bytes; these are
environment-check allocations, not model-study memory measurements.

Report: outputs/environment/report.json. It contains versions/device facts, no hostname,
user identity, GPU UUID or private filesystem paths. A sandbox run can lack GPU access even
when the host works; compare execution contexts before diagnosing a driver failure.

Reproduction:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install torch==2.14.1+cu130 torchvision==0.29.1+cu130 \
  --index-url https://download.pytorch.org/whl/cu130
.venv/bin/python -m pip install -e '.[dev,phase2,research]'
.venv/bin/python scripts/check_environment.py
```

requirements/research-python314-cu130.txt records the installed package versions. The
initial package-resolution pass downloaded wheels to inspect compatibility; some NVIDIA
wheels were transferred again during installation. The conservative total transfer estimate
for both passes plus application dependencies is below 7 GB, below the 10 GB cap. No imagery
archive or pretrained weights were downloaded during this continuation.
