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

**Phase 4, revision 7 (2026-12-10): a retrained model, tested once on the Camp Fire.** A
class-balanced model that gives every fire equal weight beats last round's model on the 11
fires it was chosen on (ranking score 0.855 against 0.832). On Camp (2018, Butte County),
a fire from a region no model had seen, the lead was too small to be sure of: 0.828 against
0.817, a difference of +0.011 (95% interval −0.011 to +0.035). The registered hypothesis is
not supported, so the app keeps last round's model as the default and offers the new one
beside it. More important: in Camp's first two hours, when most of Paradise's homes were
still ahead of the fire, both models ranked homes at chance, while distance to the fire scored
0.76. The registered average, which weights every hour equally, hid this. Pilots for a
next round (reweighting, fewer inputs, wind-stretched distance) found no robust fix, so no new
test fire was spent. Details: [ACTIVE_FIRE_RESULTS.md](docs/ACTIVE_FIRE_RESULTS.md) and
[D046–D050](docs/DECISIONS.md).

**Phase 4, revision 4 (2026-12-10): active-fire forecasting on many fires.** A model trained on
ten Southern California fires (2018–2025) and tested once on the held-out Mountain fire ranks
every home in the area much better than distance to the fire: ranking score 0.950 against
0.705, a difference of +0.244 (95% interval +0.137 to +0.399). The registered hypothesis is
supported. It is also better than the model trained on Palisades alone (0.862). Inside the
burn area, which inspected home is lost is still not predictable. On Palisades itself, the
earlier Palisades-trained model remains the most accurate. Details:
[ACTIVE_FIRE_RESULTS.md](docs/ACTIVE_FIRE_RESULTS.md) and [D040–D045](docs/DECISIONS.md).

**Phase 3 (2026-11-05): real classifiers trained and evaluated.** All 12,081 Palisades DINS
records were turned into a versioned dataset (`emberestimate-palisades-v0.3`: NAIP 2024 pre,
Maxar January 2025 post, 224 px crops, automated QC tiers, 937.5 m block splits), and 49
Palisades models (plus 3 Eaton fine-tunes) were trained on an RTX 4070. The released binary model (post-only ResNet-18) agrees with
DINS destroyed/not-destroyed labels at macro-F1 **0.984 [0.971, 0.988]** on held-out Palisades
blocks and **0.983 [0.979, 0.986]** zero-shot on 11,798 Eaton buildings built with the same
pipeline (`emberestimate-eaton-v0.1`). Paired pre/post models are **not** better than post-only.
A 3-class model reaches macro-F1 0.74, but partial damage (Affected/Minor/Major) is largely not
separable (recall ≈ 0.3). Data, crops, predictions and weights stay local: Maxar imagery is
CC BY-NC 4.0 and DINS reuse terms are unconfirmed.

Start with the [Phase 3 results](docs/PHASE3_RESULTS.md), [dataset counts and gates](docs/PHASE3_COUNTS.md),
[decisions D021–D026](docs/DECISIONS.md), the [model card](docs/MODEL_CARD.md) and
[data card](docs/DATA_CARD.md). Phase 2's 157-record QC pilot remains as history in
[PROJECT_STATUS.md](docs/PROJECT_STATUS.md).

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

## Phase 3 reproduction, inference and real-model app

Exact commands are in [REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md#phase-3-palisades-dataset-classifiers-and-eaton-cross-event-test):
acquisition (`scripts/phase3_sources.py`, about 3.7 GB, resumable), dataset build and
validation (`scripts/build_phase3.py`, `scripts/validate_phase3.py`), the training grid
(`scripts/run_phase3_grid.py`), Eaton scoring, the label audit and the frozen release
(`scripts/finalize_phase3_model.py`). Run heavy steps one at a time under a memory cap.

Building-damage inference on new imagery (research estimates only; outputs carry review
flags and no input address fields):

```bash
.venv/bin/emberestimate predict --footprints buildings.geojson \
  --pre pre_fire.tif --post post_fire.tif \
  --model outputs/release/final_model --backend onnx --output predictions.geojson
```

`--bbox W S E N` fetches ORNL/FEMA footprints instead; `--backend torch --device cuda` uses
the GPU (about 266 buildings/s on an RTX 4070, end to end).

Real-model app pages (map, building inspector, galleries, measured tables) are opt-in and
loopback-only because they show restricted imagery and labels:

```bash
EMBER_REAL_MODEL=1 PYTHONPATH=src .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

## EmberEstimate Explorer (plain-language app)

The easiest way to look at the results. A satellite map of each fire coloured by what the
model said, what inspectors found, or where the model was wrong. Each house has a
drag-to-compare before/after photo, a neighbourhood view and a timeline of the fire. There is
an hour-by-hour fire replay with a play button, a "beat the model" quiz and report cards in
everyday words. It is local-only. Guide: [docs/EXPLORER.md](docs/EXPLORER.md).

```bash
.venv/bin/python scripts/run_explorer.py
```

## Phase 4 active-fire forecasting replay

Hour-by-hour replay of the research forecasts for Palisades (out-of-fold) and Eaton (single
held-out test): the fire area known from satellite detections, buildings already reached and
the risk ranking of buildings not yet reached. It is opt-in and loopback-only, because it
shows DINS-derived outcomes. Pipeline and results are in
[ACTIVE_FIRE_RESULTS.md](docs/ACTIVE_FIRE_RESULTS.md).

Run every stage, then open the app (fetch about 1 GB on the first run; drop `--skip-fetch`):

```bash
.venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
```

The Eaton test step runs only once and is skipped afterwards. App only, on existing outputs
(`--app-only`), or directly:

```bash
.venv/bin/python scripts/active_fire/run_all.py --app-only
```


```bash
EMBER_FORECAST=1 PYTHONPATH=src .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

## EmberEstimate web app (forecast replay and results)

A simpler front end for the Phase 4 outputs: a full-screen map with a play/pause timeline, a
Compare page that sets what the inspectors found beside what the model predicted (new model,
earlier model or distance), a Results page in plain language and an About page. FastAPI backend
(`src/emberestimate/webapp`) and React + MapLibre front end (`web/`); loopback-only.

```bash
uv pip install --python .venv/bin/python fastapi uvicorn
cd web && npm install && npm run build && cd ..
.venv/bin/python scripts/run_app.py          # opens http://127.0.0.1:8600
.venv/bin/python scripts/run_app.py --demo   # made-up demo data, to try it without outputs
```

Node.js is needed only to build the front end (`brew install node` on a Mac). Details:
[WEB_APP.md](docs/WEB_APP.md).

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

- [Work report and handoff PDF (2026-12-03)](output/pdf/EmberEstimate_Work_Report_2026-12-03.pdf)
  and [session summary](docs/SESSION_SUMMARY_2026-11-30.md)
- [Explorer app guide (plain language)](docs/EXPLORER.md)
- Active-fire forecasting: [results](docs/ACTIVE_FIRE_RESULTS.md),
  [starting state and staged plan](docs/ACTIVE_FIRE_START.md),
  [paper and repository review](docs/ACTIVE_FIRE_REVIEW.md),
  [research roadmap](docs/RESEARCH_ROADMAP_2026-11-29.md)
- Reading: [paper index and reading guide](<papers to read/README.md>),
  [five-paper shortlist](<papers to read/Focus - 5 papers/README.md>),
  [20-page PDF study guide](output/pdf/EmberEstimate_Five_Paper_Study_Guide.pdf)
- [Project status and exact continuation steps](docs/PROJECT_STATUS.md)
- [Source inventory](docs/DATA_SOURCE_INVENTORY.md) and [license register](docs/DATA_LICENSES.md)
- [Feasibility report](docs/FEASIBILITY_REPORT.md) and [label crosswalk](docs/LABEL_CROSSWALK.md)
- [Data dictionary](docs/DATA_DICTIONARY.md) and [pilot review protocol](docs/PILOT_REVIEW.md)
- [Experiment plan](docs/EXPERIMENT_PLAN.md), [decisions](docs/DECISIONS.md)
- [Hardware report](docs/HARDWARE_REPORT.md) and [responsible use](docs/RESPONSIBLE_USE.md)
- Phase 3: [results](docs/PHASE3_RESULTS.md), [counts and gates](docs/PHASE3_COUNTS.md),
  [run log](docs/PHASE3_RUNLOG.md), [evaluation protocol revision 2](docs/PREREGISTERED_EVALUATION_PROTOCOL.md),
  [model card](docs/MODEL_CARD.md), [data card](docs/DATA_CARD.md)

NASA context products are distinct from NOAA, Maxar and USDA NAIP imagery. Market value,
assessed improvement value, land value, actual cash value and insurance payout are not
interchangeable with structural replacement cost. Dataset licenses remain source-specific;
this repository grants no rights to third-party imagery or inspection records.
