# EmberEstimate

**Efficient Multi-Source Building Damage Classification and Structural Loss Estimation
for the January 2025 Los Angeles Wildfires**

EmberEstimate is a research project studying visible building damage after the Eaton and
Palisades fires. The planned system combines high-resolution pre/post imagery, footprints,
official inspection labels, structure type, NASA auxiliary data, and transparent replacement-cost
assumptions. Residential, commercial, public and accessory structures remain separate evaluation
categories wherever reliable data exist.

> Research and preliminary assessment only. This is not an insurance-adjustment,
> engineering-inspection or property-appraisal system. It does not determine insurance payouts,
> coverage, land value, contents, business interruption, health or social losses, or verified repair costs.

## Current status

Phase 2's feasibility and QC deliverables are complete: conservative associations, measured
registration, georeferenced crops/masks,
NASA radar context, metadata validation and a local versioned QC snapshot. It retains **157
inspection records: 50 Eaton and 107 Palisades; 11 pass accepted QC and 146 remain review**.
The accepted subset is Eaton/residential/destroyed only. Many local alignments and ambiguous
footprints remain unresolved. **This is not a training-ready dataset. No real wildfire classifier
has been trained.** A local Streamlit application, gated training/evaluation software, generated-
data smoke checks, GPU engineering benchmarks and illustrative loss sensitivity now exist.
See the [session report](docs/FINAL_SESSION_REPORT.md),
[status](docs/PROJECT_STATUS.md), [measured tables](docs/PHASE2_COUNTS.md)
and [source comparison](docs/PHASE2_SOURCE_COMPARISON.md). The
[delivery report](docs/PHASE2_DELIVERY_REPORT.md) audits every requested completion gate and
records the remaining training prerequisites. No Phase 2 changes were pushed.

## Run the local application

The existing virtual environment is ready on this machine:

```bash
.venv/bin/python -m streamlit run app.py
```

Open http://127.0.0.1:8501. The default demonstration contains fictional buildings,
probabilities and costs; it needs no restricted dataset or trained checkpoint. Eight pages
cover the pilot, map, inspection, performance status, engineering efficiency, loss assumptions,
sources/licenses and responsible use. Private QC mode is separately opt-in and loopback-only.

The new research commands and exact installation steps are in
[REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) and
[TRAINING_ENVIRONMENT.md](docs/TRAINING_ENVIRONMENT.md). The training gate used here is
**D: synthetic software smoke tests only**, with 40/15/15 generated train/validation/test
records and zero real classifier training records. Real accuracy and actual LA dollar losses
remain unmeasured. xBD requires registration/terms acceptance by the user.

## Install and check

Python 3.11+ supports the initial standard-library tools. The current full environment is
verified on Python 3.14.4 with torch 2.14.1+cu130 and torchvision 0.29.1+cu130.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
.venv/bin/emberestimate doctor
```

For the implemented CPU Phase 2 tools:

```bash
.venv/bin/python -m pip install -e '.[dev,phase2]'
.venv/bin/python -m pytest -q
.venv/bin/python scripts/validate_phase2.py data/processed/emberestimate-pilot-v0.1
```

View the measured before/after figures on a Linux desktop:

```bash
xdg-open data/processed/emberestimate-pilot-v0.1/gallery/eaton-registration.png
xdg-open data/processed/emberestimate-pilot-v0.1/gallery/palisades-registration.png
```

The local frozen files already exist on the development machine; raw data are not in Git.
For reacquisition/reproduction on another machine, start in the repository root:

```bash
.venv/bin/python scripts/phase2_sources.py
.venv/bin/python scripts/build_phase2.py --output data/phase2/new-candidate
.venv/bin/python scripts/review_phase2.py data/phase2/new-candidate --output outputs/phase2/new-review
```

Acquisition needs internet access; the metered range proxy targets Linux. Inspect source rights
and new imagery before accepting records. Frozen versions are never overwritten. The freeze
command is `scripts/freeze_phase2.py`, with candidate and a fresh output directory; changed source
data or QC decisions require a new version and review. The accelerated brief permits gated
training and synthetic smoke tests; no push is authorized.
The existing GPU works on the host: RTX 4070, 12,282 MiB, driver 595.91.07. Sandbox NVML failure
must not be mistaken for a driver fault. The installed CUDA 13.0 PyTorch runtime passes GPU
forward/backward and mixed-precision checks without changing the system driver.

No dependencies are required to run the initial tools and tests directly:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m emberestimate doctor
PYTHONPATH=src python3 -m emberestimate metadata \
  'https://maxar-opendata.s3.amazonaws.com/events/WildFires-LosAngeles-Jan-2025/collection.json' \
  data/metadata/maxar-collection.json
```

The metadata command accepts HTTPS, caps each response at 2 MB, refuses overwrites, rejects
binary imagery and writes a timestamp/hash sidecar. It does not establish licensing rights or
download a training dataset. Inspect metadata and terms first. Any individual or grouped
download expected to exceed **10 GB** requires user approval, including cumulative imagery
reads. Data, private information, rasters and checkpoints must stay out of Git.

## Research stages

0. Repository and hardware audit; minimal scaffold.
1. Source/license discovery and at least 20 visually reviewed matched structures.
2. Geospatial alignment, matching, masks, crop extraction and event-held-out pilot dataset.
3. Majority, post-only, difference, tabular and compact Siamese baselines.
4. Controlled ablations, NASA auxiliary features and calibration.
5. Compact architecture and RTX 4070 efficiency study.
6. Replacement-cost × expected damage ratio, with uncertainty and source/year provenance.
7. Research application with maps, imagery, review flags and preliminary loss ranges.
8. Verified paper, expanded thesis report, figures and presentation.
9. Future WRF-SFIRE design only, after evaluation; separate from this implementation.

## Documentation

- [Project status and exact continuation steps](docs/PROJECT_STATUS.md)
- [Source inventory](docs/DATA_SOURCE_INVENTORY.md) and [license register](docs/DATA_LICENSES.md)
- [Feasibility report](docs/FEASIBILITY_REPORT.md) and [label crosswalk](docs/LABEL_CROSSWALK.md)
- [Data dictionary](docs/DATA_DICTIONARY.md) and [pilot review protocol](docs/PILOT_REVIEW.md)
- [Experiment plan](docs/EXPERIMENT_PLAN.md), [decisions](docs/DECISIONS.md)
- [Hardware report](docs/HARDWARE_REPORT.md) and [responsible use](docs/RESPONSIBLE_USE.md)

NASA context products are distinct from NOAA, Maxar and USDA NAIP imagery. Market value,
assessed improvement value, land value, actual cash value and insurance payout are not
interchangeable with structural replacement cost. Dataset licenses remain source-specific;
this repository grants no rights to third-party imagery or inspection records.
