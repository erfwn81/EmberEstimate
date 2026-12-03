# EmberEstimate — session summary (2026-11-30): literature review and Phase 4 active-fire forecasting

## 1. Project background (before this session)

EmberEstimate is a research repository (GitHub `erfwn81/EmberEstimate`) about wildfire damage to buildings from the January 2025 Los Angeles fires: **Palisades** and **Eaton**.

- **Phases 0–2.** Repository scaffold, data-source and license audits, a pilot dataset and QC tooling.
- **Phase 3** (branch `phase3-palisades-dataset`, head `2afaeb9`, PR erfwn81/EmberEstimate#1, open and **not merged**). Image classifiers that reproduce CAL FIRE DINS damage inspections from overhead imagery.
  - **Imagery:** Maxar post-fire (CC BY-NC 4.0) and NAIP pre-fire.
  - **Data:** all 12,081 Palisades DINS records (train, validation and test by 937.5 m imagery blocks); all 18,428 Eaton records as a zero-shot test only.
  - **Frozen models:** post-only ResNet-18. Binary destroyed vs not: macro-F1 0.984 on the Palisades test; 0.983–0.987 zero-shot on Eaton. 3-class: macro-F1 ≈ 0.74; "damaged" recall ≈ 0.3.
  - **Paired inputs:** pre/post models gave no gain over post-only.
  - **Limits:** these models only label damage *after* the fire. The post images were taken on 2025-01-10 to 01-16, after most destruction (January 7–8).
- **Standing rules from the user.**
  - No AI attribution in commits or PRs.
  - Data, imagery, predictions and weights stay git-ignored.
  - Never store addresses or owner information.
  - Maxar is noncommercial only; DINS reuse terms are unconfirmed, so derived outputs stay local.
  - Downloads beyond 10 GB need approval; no accounts, agreements, purchases or paid cloud.
  - Heavy jobs run under `systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G`, one at a time (an earlier OOM crash).
  - Push only feature branches; open PRs as drafts; never merge.

## 2. The new research question

The user's professor asked: *while a fire is burning, can we predict which houses are at risk of burning?* This became **Phase 4: active-fire building-risk forecasting**.

DINS records only the final outcome, inspected after the fire. It has no time of damage, so ignition time cannot be learned. The defensible target is:

> At a forecast issue time *t*, among residential buildings **not yet inside the fire area known at *t***, does information available at *t* (fire position, spread, forecast wind) rank **eventual DINS destruction** better than pre-fire building and terrain features alone? Does the result hold on a fire the model was never tuned on?

## 3. Literature and repository review (all papers read; repositories inspected, not executed)

The papers live in `papers to read/` (PDFs are git-ignored). The review is in `docs/ACTIVE_FIRE_REVIEW.md`.

### Core papers

**Farajpoor & Narimani 2026** (arXiv 2608.22293), Palisades GeoAI.
- **Data:** 9,883 residential DINS records (56.3% destroyed); 37 pre-fire predictors in 0–30 / 30–100 / 100–300 m rings (3DEP terrain, Sentinel-2 NDVI/NDMI, Landsat LST, LANDFIRE fuels, OSM buildings and roads, assessor year built and value).
- **Validation:** 5-fold 1 km spatial blocks with nested tuning.
- **Results:** XGBoost AUC 0.921 with random CV vs 0.753 with spatial CV; logistic 0.756. Building count within 100 m is the strongest association (OR 3.74 per SD in the paper; the repo README says 4.12).
- **Code and data:** an MIT repo that ships a per-building feature table.

**Zamanialaei et al. 2025**, California structure risk.
- **Data:** five fires (Tubbs, Thomas, Camp, Kincade, Glass), ~47,742 structures.
- **Weaknesses:** a random 80/20 split, DINS hardening fields recorded after the fire, and ELMFIRE/HAMADA post-fire reconstructed fire intensity.
- **Result:** XGBoost 82% accuracy, with structure separation distance as the top feature. Repo `berkeley-firelab/DINS_data_analysis` has **no license**.

**Wang et al. 2026**, WUI-CAST (preprint).
- **Method:** a Dynamic Bayesian Network (Safe → Ignite → Fire → Burned) with ember and local propagation and particle filtering of building reports.
- **Data:** Camp Fire, 11,854 buildings, NIST timeline reports.
- **Evaluation idea worth copying:** score only buildings first reported *after* the forecast was issued; Recall@10% rose from 29% to 84% and from 0% to 44% in two 30-minute windows.
- **Weaknesses:** 47 scored buildings, one fire, an assumed observation likelihood, uncalibrated probabilities, and no public code.

### Supporting papers

- **Young et al. 2025** (neighborhoods as fuel): susceptibility vs exposure; which building features can be measured remotely (Table 5); post-fire indices leak future information.
- **Roberts et al. 2017** (blocked cross-validation): random CV is optimistic for structured data; blocks should be at least the range of residual autocorrelation.
- **Others skimmed:** Cohen 2000 (home ignition zone, 10–40 m), Syphard & Keeley 2019, Syphard 2012, Maranghides 2021 (NIST Camp Fire timeline), FARSITE, WRF-SFIRE, Fire-EnSF (perimeter assimilation, MIT code), xBD, Guo calibration, Jain ML review.

### Repositories and licenses

| Repository | License |
|---|---|
| Palisades GeoAI | MIT |
| Fire-EnSF | MIT |
| DamageMap | CC BY-NC-SA |
| xView2 baseline | BSD-3 |
| ELMFIRE | Commons Clause |
| WUI-CAST | no code found |

## 4. Branch setup

- **Branch.** `codex/active-fire-forecasting-app`, created from the Phase 3 head `2afaeb9`.
- **Reading files.** The user's earlier reading-guide branch (`codex/research-reading-guide-2026-11-29`) is based on the old `main`; merging it would delete the Phase 2/3 code. Its eight documentation files were copied **file by file** instead: roadmap, reading guide, five-paper shortlist, and the 20-page PDF study guide (hash verified).
- **Decision numbering.** The user's uncommitted reading decisions in the main checkout were numbered D021–D026, which collide with Phase 3's D021–D026. They were renumbered **D027–D032** on the branch. The main checkout's uncommitted files were not touched.
- **Prompt critique.** The user's draft prompt was judged too large for one run and was turned into a gated five-stage plan. The prompt assumed ignition-time data, did not define which buildings get scored, did not name fire roles, and asked for an app before any results existed.
- **Fire roles (user's decision).** **Palisades = development; Eaton = test, scored once.** The user then asked for every stage in one pass, without questions.

## 5. Protocol revision 3

`docs/PREREGISTERED_EVALUATION_PROTOCOL.md` was committed **before any Phase 4 model was fitted**. Amendment 1 was added **before any Eaton score**.

- **Population.** DINS residential records (Single/Multi Family Residence, Mixed Commercial/Residential, Mobile Home); Inaccessible excluded. Label: Destroyed (>50%) = 1, everything else = 0. Palisades has 9,864 buildings, Eaton 12,180.
- **Issue times.** Hourly, from the first full hour after discovery, for 36 h. Discovery times from WFIGS: Palisades 2025-01-07 18:30 UTC; Eaton 2025-01-08 02:18:47 UTC.
- **Information rule.**
  - At *t*, use only detections whose NOAA archive creation time is ≤ *t*, and the latest HRRR run initialised ≤ *t* − 2 h.
  - Never used: perimeters, post-fire imagery, DINS construction fields, assessor data, other buildings' outcomes.
- **At-risk set.** A building is "reached" if it lies inside a known GOES fire-pixel footprint or within one pixel radius of a known VIIRS detection. Only unreached buildings are scored at *t*.
- **Static features**, computable identically for any fire:
  - footprint area, nearest-building distance, building counts within 30/100/300 m (ORNL/FEMA USA Structures);
  - elevation, slope, 100 m mean slope, 300 m TPI, northness, eastness (3DEP 10 m);
  - distance to wildland fuel and wildland share in 0–30/30–100/100–300 m rings (LANDFIRE LF2024 FBFM40).
- **Dynamic features:**
  - log distance to the known fire area, and to fire detected in the last 2 h;
  - approach rate over 3 h;
  - cosine between the forecast wind at the nearest recent detection and the direction to the building;
  - an ember-exposure proxy: Σ exp(−d / 1.5 km) · (0.25 + 0.75 · positive cosine) over recent detections within 6 km;
  - wind speed at the front, maximum gust at the building, hours since discovery, and a VIIRS-seen flag.
- **Models (fixed, no tuning).** Logistic regression (median imputation, log1p of distances, counts and areas, standardisation, C = 1). sklearn HistGradientBoosting (depth 4, learning rate 0.05, 300 iterations, L2 1.0); XGBoost is not installed. Feature sets: S (static), D (dynamic), SD (both). Baselines: prevalence, and the unfitted ranking by −distance to the known fire area.
- **Evaluation.**
  - 5-fold GroupKFold over 937.5 m blocks on Palisades, scored out-of-fold.
  - Per eligible issue time (≥ 50 destroyed and ≥ 50 not destroyed among at-risk buildings): ROC-AUC, average precision, Recall@10%, Brier score, calibration slope.
  - **Primary metric:** mean ROC-AUC over eligible issue times, SD-logistic minus S-logistic, on Eaton, with a 95% interval from 1,000 resamples of 937.5 m blocks (paired). The claim needs the interval above 0.
- **Amendment 1 (regional secondary population).** The Palisades development run showed that inside the DINS-only population, distance to the fire ranks *below chance*: DINS only inspects buildings in and around the eventual burn area. The amendment added a secondary population:
  - DINS records **plus** uninspected USA Structures residential footprints of at least 60 m², more than 15 m from any DINS point, inside the fixed region (DINS extent + 600 m);
  - uninspected buildings are labelled not destroyed (an assumption);
  - Palisades then has 21,152 buildings and Eaton 41,008.
  - The primary analysis was unchanged.

## 6. Data downloaded (about 1.0 GB in total, all free and account-free, all git-ignored)

| Source | What | Volume and latency |
|---|---|---|
| GOES-18 ABI L2 FDC CONUS (AWS `noaa-goes18`), 2025-01-07 18:00 to 01-09 18:00 UTC | Fire pixels every 5 min; footprints ~2.3 × 2.7 km | 576 files, 131 MB; median creation latency **1.6 min** |
| VIIRS I-band enterprise active fires, S-NPP / NOAA-20 / NOAA-21 (AWS `noaa-nesdis-*-pds`) | 375 m fire pixels | 30 granules over LA, found by range-reading 2,463 headers; 39 MB; median latency **43 min** |
| HRRR 10 m U/V and surface gust (AWS `noaa-hrrr-bdp-pds`), 45 hourly runs × leads 3/5/7 h | Forecast wind; grid-relative winds rotated to earth-relative | Byte-range fetches of 820 MB, cropped on arrival to 3 MB |
| ORNL/FEMA USA Structures | Footprints, DINS extent + 600 m | 23,333 (Palisades) and 50,053 (Eaton) |
| USGS 3DEP 1/3″ | Terrain; windowed COG reads, 10 m | — |
| LANDFIRE LF2024 FBFM40 | Fuel types, 30 m | — |
| WFIGS | Discovery times; Eaton origin; final perimeters for context only | — |
| Farajpoor feature table (GitHub commit `c7515c0f53`) | Stage 1 replication only | 5 MB |

- **Fire attribution.** Detections are assigned to each fire by causal clustering: within 6 km of a seed, or within 3.5 km of an already-attributed detection that was available no later. The Eaton seed is the WFIGS origin; WFIGS has no Palisades origin, so that seed is the Pacific Palisades locality. Attributed detections: Palisades 5,482 GOES + 2,907 VIIRS; Eaton 2,609 GOES + 1,533 VIIRS.
- **Unavailable source.** NIFC incident infrared perimeters (ftp.wildfire.gov) returned 404, so fire position comes only from satellites.

## 7. Results

### Stage 1: static baseline on Palisades (gate passed)

All 9,864 records matched the Farajpoor table within 5 m, with 100% label agreement.

| Model | Fold AUC | Published |
|---|---|---|
| Farajpoor M3 predictors, logistic | **0.754 ± 0.070** | 0.756 ± 0.092 |
| Farajpoor M3 predictors, boosted | 0.795 ± 0.068 | XGBoost 0.753 ± 0.060 |
| Farajpoor M3 without assessor fields | 0.752 | — |
| Portable static set, logistic / boosted | 0.724 / 0.746 | — |

The portable set has no assessor data, no Sentinel-2 vegetation indices and no road metrics. The assessor fields add nothing.

### Stage 2: timing audit (gate passed)

- **Palisades.** 30 minutes after ignition, 8,300 of 9,864 residences were still outside the known fire area, and 5,024 of those were later destroyed. 17 issue times had at least 50 later-destroyed at-risk buildings (the gate needed 2).
- **Eaton.** 10,256 of 12,180 residences were at risk at 03:00 UTC; every residence was reached by 14:00 UTC.
- **Caveat.** GOES footprints are coarse, so "reached" is conservative.

### Stage 3: Palisades development, out-of-fold (17 eligible issue times)

Mean AUC over issue times, with 95% block-bootstrap intervals.

| Model | Inspected (DINS) AUC | Regional AUC |
|---|---|---|
| Static, logistic | 0.577 | 0.815 |
| Dynamic only, logistic | 0.587 | 0.851 |
| Static + dynamic, logistic | 0.583 | 0.871 |
| Static, boosted | 0.629 | 0.912 |
| Static + dynamic, boosted | 0.628 | 0.938 |
| Distance to fire (unfitted) | **0.466** (below chance) | 0.622 |
| SD − S, logistic | +0.006 [−0.010, +0.022] | **+0.056 [+0.016, +0.096]** |

### Stage 4: Eaton test, scored once (10 eligible issue times, 03:00–12:00 UTC on 2025-01-08)

| Model | Inspected AUC | Inspected Recall@10% | Regional AUC | Regional Recall@10% |
|---|---|---|---|---|
| Static, logistic | 0.503 | 0.097 | 0.267 | 0.009 |
| Dynamic only, logistic | 0.533 | 0.092 | 0.525 | 0.118 |
| Static + dynamic, logistic | 0.514 | 0.085 | 0.536 | 0.119 |
| Static, boosted | 0.578 | 0.126 | 0.333 | 0.037 |
| Static + dynamic, boosted | 0.575 | 0.117 | **0.718 [0.64, 0.81]** | **0.211** |
| Distance to fire (unfitted) | 0.565 | 0.094 | 0.657 [0.58, 0.75] | 0.166 |

- **Primary result (inspected, SD − S logistic): +0.011, 95% interval [−0.033, +0.033] → NOT SUPPORTED.**
- **Regional secondary.** SD − S logistic +0.269 [+0.121, +0.346]; boosted SD − S +0.385 [+0.274, +0.516].
- **Exploratory, not pre-registered.** Boosted SD minus distance-only: +0.06 [−0.03, +0.15] regional and +0.01 [−0.10, +0.08] inspected. On Eaton, the best model is not reliably better than plain distance to the detected fire.
- **Calibration.** Probabilities trained on Palisades do not transfer to Eaton (calibration slope 0.2–0.4, negative for the static models regionally), so the app shows rankings, not probabilities.

### Why static models reverse between fires

Pooled univariate AUCs, regional population:

| Feature | Palisades | Eaton |
|---|---|---|
| Elevation | 0.32 | 0.97 |
| Distance to wildland | 0.55 | 0.29 |
| Downwind cosine | 0.80 | 0.45 |

In Palisades, destroyed homes were lower than the unburned ones; in Eaton, they were higher, in the Altadena foothills above flat, unburned Pasadena. A static model learns where one fire burned, and that geography doesn't carry over.

### Interpretation

- **Where it works.** Knowing where the fire is (satellite detections plus forecast wind) helps say **which part of a region will burn**.
- **Where it doesn't.** It does **not** say which inspected house inside the burn area survives. Survival likely depends on construction, defensible space, firefighting and ember micro-exposure, none of which are observed here.
- **Limits:**
  - two fires, with one test fire and ten test hours;
  - coarse GOES pixels; no aerial or perimeter data;
  - the regional analysis assumes uninspected = not destroyed;
  - DINS label noise;
  - DINS terms are unconfirmed, so maps and predictions stay local.

## 8. Software delivered

### Package `src/emberestimate/active_fire/`

- `__init__.py`: fire definitions and ignition times.
- `sources.py`: S3 listing, satellite file-name time stamps (scan start, end and creation), VIIRS header-bound range reads, HRRR `.idx` byte-range parsing.
- `detections.py`: GOES pixel footprints in UTM; VIIRS pixels with bilinear interpolation of the 64-pixel sampled geolocation grid.
- `dataset.py`: building tables, static features, causal fire attribution, the HRRR wind reader with a latency rule and earth-relative rotation, distance to the known fire area, dynamic features, the vectorised ember sum, arrival-time diagnostics, the regional population, and row assembly.
- `modeling.py`: fixed models, Recall@k, calibration slope, metrics per issue time, block bootstrap, summaries.

### Scripts `scripts/active_fire/`

- `fetch_inputs.py`
- `build_dataset.py [--population regional]`, which also writes the Stage 2 audit
- `stage1_static.py`
- `stage3_dynamic.py --population dins|regional`
- `eaton_test.py`, which runs once; a lock prevents rescoring
- `run_all.py`, which runs every stage, each under the memory cap:

```
.venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
.venv/bin/python scripts/active_fire/run_all.py --app-only
```

A full rerun reproduced every result exactly.

### App and tests

- **App.** `app_forecast.py` is wired into `app.py` behind `EMBER_FORECAST=1` and runs on loopback only. The "Forecast replay · active fire" page offers fire, population and model selection, an issue-time slider, GOES and VIIRS fire overlays, reached vs at-risk buildings, the top 10% highlighted, and a hindsight outcome toggle. It has a matplotlib static map, because pydeck needs WebGL.
- **Tests.** `tests/test_active_fire.py` has 14 synthetic tests and skips when the optional dependencies are missing. A new `active-fire` extras group was added to `pyproject.toml`. The full suite passes (90 passed, 1 skipped), `ruff` is clean, the release audit has no findings, and CI is green.

### Documentation

`docs/ACTIVE_FIRE_REVIEW.md`, `docs/ACTIVE_FIRE_START.md`, `docs/ACTIVE_FIRE_RESULTS.md`, protocol revision 3 with amendment 1, decisions D027–D036 in `docs/DECISIONS.md`, and updates to `docs/PROJECT_STATUS.md`, `docs/DATA_LICENSES.md` and `README.md`.

## 8b. Plain-language Explorer app (added after the user asked for something easier)

- **What it is.** `app_explorer.py` plus `src/emberestimate/explorer.py`. Data comes from
  `scripts/build_explorer_data.py` (stored in `outputs/explorer/`). It starts with
  `.venv/bin/python scripts/run_explorer.py` (http://127.0.0.1:8510) and runs on loopback
  only.
- **Pages:**
  - **Start here.**
  - **Damage map:** an Altair map over the project's own NAIP and Maxar mosaics (no WebGL);
    colour by model, inspectors or right/wrong; click to select; zoom in.
  - **House details:** model vs inspector cards; a drag-to-compare before/after photo;
    side-by-side photos; a neighbourhood view read live from the block tiles; the Phase 4
    hour-by-hour risk timeline; plain-language quality notes; quick picks (any, wrong,
    right, partial, unsure).
  - **Fire replay:** hour by hour, with a play button, a fire overlay, the warning list and
    a reveal toggle.
  - **Beat the model:** a quiz.
  - **How good is it?:** report cards.
  - **Help.**
- **Fair-test numbers** match Phase 3 exactly: 2,668 Palisades and 11,798 Eaton houses,
  with 97.7% and 97.8% of destroyed houses found.
- **Tests.** `tests/test_explorer.py` has 10 tests; the full suite passes (100 passed).

## 9. Git state

- **Branch.** `codex/active-fire-forecasting-app` is pushed. Commits, oldest first:

| Commit | Content |
|---|---|
| `b229d5a` | review and plan |
| `29738d6` | protocol revision 3 |
| `d5ac273` | amendment 1 |
| `48ccaaa` | pipeline and tests |
| `ceef219` | Eaton results and app |
| `6a9cc0e` | CI fix |
| `d6269a2` | one-command runner |

- **Draft PR** erfwn81/EmberEstimate#2, stacked on `phase3-palisades-dataset` (PR #1). Nothing is merged.
- **Local-only outputs.** `reports/active_fire/*.json` (git-ignored by the repository rule), plus `data/active_fire/` and `outputs/active_fire/models/`.

## 10. Possible next steps

1. **Fix the geography reversal.** Use fire-relative static features (for example, elevation relative to the fire front or the nearest detection) instead of absolute ones.
2. **Strengthen static features** for both fires: Sentinel-2 vegetation from a public STAC, and road metrics.
3. **Better fire-position data:** NIROPS infrared perimeters if they can be obtained, a finer at-risk rule, and mesoscale GOES (1-minute) sectors.
4. **More test fires.** Ideally fires with timed observations, such as the Camp Fire and its NIST timeline, which would allow a WUI-CAST-style evaluation of time-to-impact rather than eventual destruction.
5. **Calibrate per fire,** or report rankings only.
6. **Propagation and assimilation.** Try a WUI-CAST-like model once timed building observations are available.
