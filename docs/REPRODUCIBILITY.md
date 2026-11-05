# Reproducibility checklist

- [x] Src-based package, minimal runtime, environment diagnostics and CPU smoke tests.
- [x] Bounded metadata retrieval with hashes, timestamps, URL and content type.
- [x] Address-free public pilot queries and repeatable, local-only inspection command.
- [x] Label crosswalk, source/license register and versioned decisions.
- [x] Codex visually reviewed 28 candidates; 20 accepted for local feasibility, eight for expert review.
- [ ] Resolve public dataset/derivative redistribution terms.
- [x] Freeze local v0.1 QC snapshot with source/asset hashes, dispositions and limitations.
- [x] Quantify supported alignment residuals; flag missing local measurements and conflicts.
- [x] Document event-disjoint development recommendation; splits remain unassigned.
- [x] Verify host GPU, VRAM and driver; initial sandbox failure corrected.
- [ ] Establish compatible PyTorch/CUDA and a training-ready, permission-cleared dataset.
- [ ] Train compact baselines with seeds/configs/checkpoint resumption.
- [ ] Record calibration, structure-type evaluation, severe-damage errors and efficiency.
- [ ] Validate cost basis, year, assumptions and uncertainty propagation.
- [ ] Produce measured paper/thesis results and application with approved demonstration data.

Development versions used locally are captured in requirements/phase1-python314.txt. This is an
observed environment snapshot, not a universal GPU lockfile. CI tests other Python versions;
check actual run status on GitHub rather than inferring success from workflow presence.

Phase 2 adds requirements/phase2-python314.txt. Its final 32 tests plus four subtests pass locally;
new CI has not run remotely because pushing is not authorized. Metadata/asset checks pass,
but 146 records remain review and Palisades has no accepted full-QC example yet. The
reproducibility milestone is a QC snapshot, not completion of training-data readiness.

## Accelerated software reproduction

The newer evidence supersedes the old environment/software checklist where explicitly stated:
PyTorch/GPU, model infrastructure, synthetic smoke runs, engineering timing and the application
are now verified. Real classifier, calibration and loss-validation gates remain open. No remote
CI success is implied. Type checking is not configured. Use a fresh output path on repeat runs.

Install using TRAINING_ENVIRONMENT.md. The pinned observed package list is
requirements/research-python314-cu130.txt; Python 3.14/CUDA 13.0 wheels were verified locally.
Keep data/ and outputs/ local. The two namespaces are intentional: emberestimate contains
the preserved Phase 2 geospatial pipeline; ember_estimate contains the new research lifecycle.

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python scripts/check_environment.py
.venv/bin/python scripts/validate_phase2.py data/processed/emberestimate-pilot-v0.1
.venv/bin/python scripts/audit_readiness.py --output outputs/readiness-new
```

Real data acquisition: follow EXTERNAL_DATA_ACCESS.md. xBD registration/terms are a user
action; no credentials are stored. Inspect actual archive bytes and seek approval before
>10 GB. The adapter CLI takes explicit pre/post PNG, pre/post JSON, wildfire event and fresh
output directory. It retains pending QC, unknown types and unclassified exclusions. Actual
release registration/identity/rights/common-CRS crop extents must be verified before training.
Do not overwrite the Phase 2 freeze or reinterpret generated fixtures as xBD samples.

Synthetic software-only reproduction (the default manifest already exists on this machine;
generate only on a fresh checkout or choose a new directory/config):

```bash
.venv/bin/python -m ember_estimate.data.synthetic
.venv/bin/python -m ember_estimate.training.train \
  --config configs/train/development_smoke.yaml --output outputs/training/my-smoke
.venv/bin/python -m ember_estimate.evaluation.evaluate \
  --config configs/eval/smoke.yaml --checkpoint outputs/training/my-smoke/best.pt \
  --output outputs/evaluation/my-smoke
```

The smoke run has 40/15/15 generated train/validation/test records and no calibration group.
Its artificial events are not real fire splits. Do not report its metrics as wildfire results.
Checkpoint loading uses weights_only; only load trusted local checkpoints. Best checkpoint
inference is supported; production checkpoint-resumption validation remains future work.

Future real-data commands are implemented but intentionally fail until data eligibility and
source rights are supplied; there is no data/eligible/records.json in this delivery:

```bash
.venv/bin/python -m ember_estimate.training.train --config configs/train/post_only_resnet18.yaml
.venv/bin/python -m ember_estimate.training.train --config configs/train/siamese_resnet18.yaml
.venv/bin/python -m ember_estimate.evaluation.evaluate \
  --config configs/eval/la_event_test.yaml --checkpoint path/to/trusted/checkpoint.pt
```

Four-class xBD and five-class DINS tasks are not automatically merged. External final
evaluation requires an unchanged preregistered protocol hash, compatible taxonomy/model,
original development-manifest integrity and cross-dataset leakage checks.

```bash
.venv/bin/python -m ember_estimate.evaluation.efficiency --config configs/eval/efficiency.yaml
.venv/bin/python scripts/loss_sensitivity.py
.venv/bin/python scripts/report_research.py
.venv/bin/python scripts/audit_release.py
.venv/bin/python -m streamlit run app.py
```

The benchmark preserves prior CSVs: change the configured output filename for a new run.
Report generation labels synthetic metrics and leaves the scientific baseline CSV empty.
Loss scenarios are hypothetical. The app binds 127.0.0.1:8501; use another explicit local
port if occupied. The default demo needs no restricted dataset or trained checkpoint.
Opt-in local QC: `EMBER_LOCAL_QC=1 .venv/bin/python -m streamlit run app.py`; do not expose
this mode publicly. Official label display is disabled unless separately enabled locally.

Manuscripts are standalone LaTeX in docs/paper and docs/thesis. Built-in source editor opening
was requested and compilation attempted; an uncached compiler bundle could not be downloaded.
No PDF/layout success is claimed and no system TeX installation was attempted.

## Phase 3: Palisades dataset, classifiers and Eaton cross-event test

Install the extras, then run heavy steps one at a time under a memory cap (each command below
is prefixed with `CAP=` in practice:
`systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G`). All outputs land in
git-ignored `data/` and `outputs/`; the cumulative download is about 3.7 GB.

```bash
.venv/bin/python -m pip install -e '.[dev,phase3,research,release]'
export PYTHONPATH=src:scripts
# Palisades acquisition (DINS, footprints, Maxar STAC audit, NAIP, blocks) and dataset
.venv/bin/python scripts/phase3_sources.py dins footprints stac naip associate msfootprints fallback plan
.venv/bin/python scripts/phase3_sources.py naip_blocks
.venv/bin/python scripts/phase3_sources.py imagery
.venv/bin/python scripts/build_phase3.py crops --workers 1
.venv/bin/python scripts/build_phase3.py finalize
.venv/bin/python scripts/validate_phase3.py data/phase3/emberestimate-palisades-v0.3
.venv/bin/python scripts/report_phase3.py data/phase3/emberestimate-palisades-v0.3 --sheet-seed 1
# Training grid (round 1 + round 2) and analysis
.venv/bin/python -m ember_estimate.training.phase3 --config configs/train/phase3/post_only_resnet18.yaml --baselines
.venv/bin/python scripts/run_phase3_grid.py
.venv/bin/python scripts/benchmark_phase3.py
.venv/bin/python scripts/report_phase3_r2.py
# Eaton (evaluation only): same pipeline with --event eaton, then frozen-model scoring
.venv/bin/python scripts/phase3_sources.py --event eaton dins footprints stac naip associate msfootprints fallback plan naip_blocks imagery
.venv/bin/python scripts/build_phase3.py --event eaton crops --workers 1
.venv/bin/python scripts/build_phase3.py --event eaton finalize
.venv/bin/python -m ember_estimate.training.phase3 --external data/phase3/emberestimate-eaton-v0.1 --runs outputs/training/phase3/<run> ...
# Label audit, validation-only selection, frozen release with ONNX
.venv/bin/python scripts/finalize_phase3_model.py audit
.venv/bin/python scripts/finalize_phase3_model.py select --task binary
.venv/bin/python scripts/finalize_phase3_model.py freeze --task binary
```

`v0.2` (pre-D024) is kept unchanged; `v0.3` was staged from it by hard link
(`build_phase3.py restage --source data/phase3/emberestimate-palisades-v0.2`). Every crop pass
runs one block per fresh process with a timeout; the acquisition and crop steps resume from
their caches. Exact selections, seeds and hashes are in DECISIONS.md, PHASE3_RUNLOG.md and
`outputs/release/final_model/SHA256SUMS`.

Inference on new rasters (research use only; see RESPONSIBLE_USE.md):

```bash
.venv/bin/emberestimate predict --footprints buildings.geojson --pre pre.tif --post post.tif --model outputs/release/final_model --backend onnx --output predictions.geojson
```

Real-model app pages (local only): `EMBER_REAL_MODEL=1 .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1`.
