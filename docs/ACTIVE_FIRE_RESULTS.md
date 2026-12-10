# Phase 4 — active-fire building-risk forecasting: results

Date: 2026-11-30, with revision 4 added on 2026-12-09 ([below](#revision-4--new-data-and-a-tuned-model-2026-12-09))
and the Park Fire test (revision 5) on 2026-12-10 ([below](#revision-5--the-park-fire-as-a-clean-third-test-2026-12-10)).
Protocol: revision 3 plus amendment 1 (docs/PREREGISTERED_EVALUATION_PROTOCOL.md), committed
before any Phase 4 model was fitted (`29738d6`) and before any Eaton score (`d5ac273`);
revision 4 was committed (`cbc1188`) before any of its features or models existed. Palisades is
development; Eaton was scored once (`scripts/active_fire/eaton_test.py`, lock file in
`reports/active_fire/`), so every later Eaton number is exploratory. Raw outputs are local:
`reports/active_fire/*.json` (git-ignored by the repository rule) and `data/active_fire/`
(data, predictions, models). Commit IDs from 3 December 2026 onward were re-issued on
10 December 2026 when the commit author name was corrected; contents and commit dates are
unchanged, so the registration order can still be checked with `git log`.

## Answer in one paragraph

With public, account-free, time-stamped data (GOES-18 and VIIRS fire detections and HRRR
wind forecasts), **knowing where the fire is helps say which part of a region will burn, but
not which inspected house in the burn area will be lost.**

- **Primary question (inspected buildings only).** On the held-out Eaton fire, adding fire
  and wind information to pre-fire building features did not improve the ranking of eventual
  destruction among buildings not yet reached. Every model was close to chance: mean AUC
  0.50–0.58. The difference was +0.011, with a 95% interval of −0.033 to +0.033. **The
  primary hypothesis is not supported.**
- **Secondary question (every residential building in the region).** Fire information
  ranked buildings far better than pre-fire features. The boosted static + dynamic model
  reached 0.72, distance to the detected fire 0.66, and static-only models 0.27–0.33. A
  static model trained on Palisades learns Palisades' geography, and that geography is
  reversed on Eaton.
- **Park Fire, the clean third test (revision 5, scored once on 2026-12-10).** Trained on both
  LA fires, the tuned model ranked Park's inspected homes below chance (0.34; previous model
  0.32; difference +0.021, −0.015 to +0.061, **not supported**), and distance to the fire did
  better (0.62). Counting every home in the area, it reached **0.93** against 0.89 (+0.040,
  +0.020 to +0.060, supported). The pattern holds on a third fire: fire data locate the part of a
  region that burns, but building-level patterns learned on one fire do not transfer to another.

## Data (all account-free; inputs carry their availability time)

| Input | Use | Volume | Terms |
|---|---|---|---|
| GOES-18 ABI L2 FDC CONUS (`noaa-goes18`), 2025-01-07 18:00 → 01-09 18:00 UTC | Fire pixels every 5 min; footprints ~2.3 × 2.7 km. Median creation latency 1.6 min | 576 files, 131 MB | NOAA open data |
| VIIRS I-band enterprise active fires, S-NPP / NOAA-20 / NOAA-21 (`noaa-nesdis-*-pds`) | 375 m fire pixels; 30 granules over LA found by 2,463 header range reads. Median latency 43 min | 39 MB | NOAA open data |
| HRRR 10 m wind and surface gust (`noaa-hrrr-bdp-pds`), 45 hourly runs × leads 3/5/7 h | Forecast wind; the run used at *t* is initialised ≤ *t* − 2 h; grid-relative winds rotated to earth-relative | 820 MB transferred, cropped to 3 MB | NOAA open data |
| ORNL/FEMA USA Structures, DINS extent + 600 m | Building density, nearest building, regional population | 23,333 / 50,053 footprints | CC BY 4.0 |
| USGS 3DEP 1/3″ (windowed COG reads), 10 m | Elevation, slope, TPI, aspect | — | Public domain |
| LANDFIRE LF2024 FBFM40, 30 m | Wildland fuel distance and ring shares | 1.3 MB | Public |
| WFIGS final perimeters and discovery times | Ignition times, Eaton origin. Perimeters are context only, never a feature | — | Public |
| Farajpoor & Narimani feature table (GitHub `c7515c0f53`, SHA-256 `a2fbc703…`) | Stage 1 replication only | 5.0 MB | MIT code; contains OSM-derived (ODbL) and DINS-derived columns |

Total new download ≈ 1.0 GB, within the 10 GB limit. Detections are assigned to each fire by
causal clustering. A detection belongs to the fire if it lies within 6 km of the seed or
within 3.5 km of a detection of that fire available no later than itself. The seed is the
Eaton origin from WFIGS; WFIGS gives no Palisades origin, so the seed there is the Pacific
Palisades locality. Attributed detections: Palisades 5,482 GOES + 2,907 VIIRS; Eaton
2,609 + 1,533.

## Stage 1 — static baseline on Palisades (gate passed)

All 9,864 residential records matched the published table within 5 m (Farajpoor: 9,883),
with 100% label agreement. Evaluation is five-fold GroupKFold over 937.5 m blocks, reported
as mean ± SD of the per-fold AUC.

| Model | Fold AUC | Published |
|---|---|---|
| Farajpoor M3 predictors, logistic | 0.754 ± 0.070 | 0.756 ± 0.092 |
| Farajpoor M3 predictors, boosted (our HGB; theirs XGBoost) | 0.795 ± 0.068 | 0.753 ± 0.060 |
| Farajpoor M3 without assessor fields, logistic | 0.752 ± 0.070 | — |
| Portable static set (ours; computable for any fire), logistic | 0.724 ± 0.087 | — |
| Portable static set, boosted | 0.746 ± 0.085 | — |

The replication is within the published spread. The assessor fields add nothing (0.754 vs
0.752), so the portable set leaves them out. It is weaker than the published set mainly
because it lacks the Sentinel-2 vegetation indices and road metrics.

## Stage 2 — timing audit (gate passed)

At each hourly issue time, a building is "reached" if it lies inside a known GOES fire-pixel
footprint or within one pixel radius of a known VIIRS detection. Thirty minutes after
ignition (19:00 UTC), 8,300 of 9,864 Palisades residences were still outside the known fire
area, and 5,024 of those were later destroyed. Seventeen Palisades issue times met the rule
of at least 50 later-destroyed at-risk buildings (needed: 2). Eaton had 10,256 of 12,180
residences at risk at 03:00 UTC, and every residence was reached by 14:00 UTC. The GOES
footprints are coarse, so "reached" is conservative: some buildings are removed from scoring
before flames arrive.

## Stage 3 — Palisades development (out-of-fold, 17 eligible issue times)

Mean over issue times; 95% intervals from 1,000 block resamples.

| Model | Inspected: AUC | Inspected: Recall@10% | Regional: AUC | Regional: Recall@10% |
|---|---|---|---|---|
| Static, logistic (S) | 0.577 [0.51, 0.65] | 0.103 | 0.815 [0.76, 0.86] | 0.369 |
| Dynamic only, logistic (D) | 0.587 | 0.100 | 0.851 | 0.371 |
| Static + dynamic, logistic (SD) | 0.583 [0.52, 0.66] | 0.108 | 0.871 [0.83, 0.91] | 0.384 |
| Static, boosted | 0.629 | 0.127 | 0.912 | 0.457 |
| Static + dynamic, boosted | 0.628 | 0.112 | 0.938 | 0.476 |
| Distance to known fire (unfitted) | 0.466 | 0.082 | 0.622 | 0.137 |
| **SD − S, logistic** | +0.006 [−0.010, +0.022] | | **+0.056 [+0.016, +0.096]** | |
| SD − S, boosted | −0.001 [−0.021, +0.021] | | +0.026 [+0.012, +0.053] | |

Rows: 41,536 inspected-building rows (8,300 buildings) and 205,720 regional rows
(19,524 buildings). Recall@10% is capped by prevalence: with 26% of at-risk buildings later
destroyed, at most 0.38 of them fit in the top 10%.

## Eaton test — scored once (10 eligible issue times, 03:00–12:00 UTC on 2025-01-08)

| Model | Inspected: AUC | Inspected: Recall@10% | Regional: AUC | Regional: Recall@10% |
|---|---|---|---|---|
| Static, logistic (S) | 0.503 [0.44, 0.58] | 0.097 | 0.267 [0.21, 0.33] | 0.009 |
| Dynamic only, logistic (D) | 0.533 [0.43, 0.61] | 0.092 | 0.525 [0.37, 0.61] | 0.118 |
| Static + dynamic, logistic (SD) | 0.514 [0.44, 0.59] | 0.085 | 0.536 [0.39, 0.61] | 0.119 |
| Static, boosted | 0.578 [0.51, 0.63] | 0.126 | 0.333 [0.25, 0.42] | 0.037 |
| Static + dynamic, boosted | 0.575 [0.52, 0.62] | 0.117 | **0.718 [0.64, 0.81]** | **0.211** |
| Distance to known fire (unfitted) | 0.565 [0.50, 0.64] | 0.094 | 0.657 [0.58, 0.75] | 0.166 |
| **Primary: SD − S, logistic, inspected** | **+0.011 [−0.033, +0.033] → not supported** | | | |
| SD − S, logistic, regional (secondary) | | | +0.269 [+0.121, +0.346] | |
| SD − S, boosted | −0.003 [−0.029, +0.030] | | +0.385 [+0.274, +0.516] | |

Test rows: 55,264 inspected (10,256 buildings) and 421,042 regional (34,009 buildings).

Exploratory, not pre-registered (`eaton_exploratory_vs_distance.json`): boosted SD minus the
distance ranking is +0.06 [−0.03, +0.15] regional and +0.01 [−0.10, +0.08] inspected. On
Eaton the best model is therefore not reliably better than distance to the detected fire.

**By hours until the building was first inside the detected area.** Regional boosted SD
scores 0.74 at 0–3 h and 0.70 at 3–12 h. On inspected buildings, every model is at or below
0.62 at every lead time.

**Calibration.** Probabilities trained on Palisades do not transfer to Eaton: the mean
calibration slope is 0.2–0.4 for inspected buildings, and the static models' slope is
negative regionally. Use rankings, not probabilities.

## Revision 4 — new data and a tuned model (2026-12-09)

Registered in docs/PREREGISTERED_EVALUATION_PROTOCOL.md (revision 4, commit `cbc1188`) before
any of its features were computed or models fitted. Every input was re-downloaded on a fresh
machine, and the revision-3 models were refitted on the same rebuild, so both arms see
identical data. Outputs: `reports/active_fire/r4_dins.json`, `r4_regional.json` and
`r4_*_secondary.json` (local). The tables are printed by `scripts/active_fire/r4_tables.py`
straight from those files.

**What was added.**

| Family | Features | Source |
|---|---|---|
| F1 vegetation | Mean NDVI and share of pixels with NDVI > 0.3, in a 0–30 m disc and a 30–100 m ring | USDA NAIP 2024, four bands read at 2.5 m (flown May 2024, before both fires) |
| F2 neighbourhood fire | Homes within 100 m already inside the known fire area, share within 300 m, distance to the nearest reached home, homes within 500 m newly reached in the last 2 h | Reached flags of the regional building set (detections available at *t* only) |
| F3 fire geometry | Number of detections, detection points within 3 km upwind (±45°), along-wind and cross-wind offset from the nearest detection | GOES-18 and VIIRS available at *t*; HRRR wind at the home |
| L learner | LightGBM tuned inside each outer fold: inner GroupKFold(3) over blocks, 25 Optuna TPE trials (seed 0) | — |

**Answer.**

- **Primary (Palisades, inspected homes, out-of-fold): not supported, by a small margin.**
  The tuned model ranked homes better than the revision-3 boosted model (mean AUC 0.665 vs
  0.629), but the 95% interval of the difference, −0.002 to +0.072, still includes zero. In 97%
  of block resamples the new model came out ahead. By the registered rule, this is a null.
- **Registered secondaries (inspected homes).** Recall@10%: 0.134 vs 0.114, difference +0.020
  (−0.015 to +0.037), not supported. Against the distance ranking the tuned model is clearly
  better: +0.199 (+0.135 to +0.312), supported (`r4_dins_secondary.json`, same resamples).
- **Where the gain comes from (descriptive).** With the revision-3 learner, the new features add
  only +0.007 (−0.016 to +0.027). Removing F1 or F2 changes that model by at most 0.001;
  removing F3 *raises* it by 0.009. Most of the improvement therefore appears to come from the
  tuned learner (28–62 leaves per tree against at most 16 for the depth-4 revision-3 model, row
  and column subsampling, stronger L2) rather than from the new data. The protocol has no tuned
  model without the new features, so this split is indicative only.
- **Learner or data? (post hoc, not registered; Palisades only).** Afterwards the same tuner
  (25 TPE trials, inner GroupKFold(3), same outer folds) was run on the 24 revision-3 inputs
  alone (`scripts/active_fire/posthoc_tuned_sd.py`, `posthoc_tuned_sd_dins.json`). It scores
  0.646, so the +0.036 splits about evenly: tuning alone +0.017 (−0.020 to +0.049), the new
  features given the tuned learner +0.019 (+0.004 to +0.037, interval above zero). Recall@10%
  moves only with the learner (+0.021, −0.006 to +0.030; new features −0.001). This corrects
  the reading above: under the tuned learner the new features do add a small, consistent
  amount on Palisades. It is development data examined many times, so it is a lead, not a
  result, and it does not change the registered outcome.
- **Lead time.** The tuned model is ahead in every lead-time bin on Palisades (pooled AUC
  0.756 vs 0.723 at 0–3 h, 0.681 vs 0.646 at 3–12 h, 0.630 vs 0.588 beyond 12 h).
- **Eaton second look (exploratory; Eaton was already used once).** Tuned on all of
  Palisades and scored on Eaton, the gain mostly disappears: 0.594 vs 0.583, difference +0.010
  (−0.024 to +0.043), and +0.029 (−0.075 to +0.088) against distance. Every model stays between
  0.56 and 0.60 on Eaton's inspected homes.
- **Reverse transfer (exploratory).** Trained on Eaton and scored on Palisades, every model
  ranks inspected homes *below* chance (0.43–0.47). Within one fire the same tuner reaches an
  inner cross-validated AUC of about 0.71 (Palisades) and 0.73 (Eaton), so what the models
  learn is specific to the fire they were trained on.
- **All homes in the area (registered secondary).** With every residential building counted
  (uninspected footprints as not destroyed), the tuned model is ahead on Palisades: 0.947 vs
  0.938, difference +0.008 (+0.004 to +0.014), and it catches more of the destroyed homes in
  its top 10% (0.506 vs 0.477, +0.029, +0.012 to +0.058). Both are supported, but the gain is
  small: this population mostly asks which part of the region burns, which the revision-3
  model already answered well. Against the distance ranking it is far ahead: +0.325 (+0.217
  to +0.459), and +0.368 (+0.208 to +0.633) in Recall@10%, both supported
  (`r4_regional_secondary.json`).
- **Eaton second look, all homes (exploratory).** Here the tuned model is *worse* than the
  revision-3 model: 0.660 vs 0.710, difference −0.050 (−0.132 to −0.010). The revision-3
  learner given the new features is level (+0.003, −0.012 to +0.017) and catches more of the
  destroyed homes in its top 10% (+0.035, +0.007 to +0.054). The tuned learner's extra
  flexibility fits patterns of Palisades that do not carry over to Eaton. Against distance it
  is level: +0.002 (−0.074 to +0.061).
- **Reverse transfer, all homes (exploratory).** Trained on Eaton (inner cross-validated AUC 0.957) and scored on Palisades, every trained model ranks the area *below* chance: tuned 0.479, revision-3 0.444, static only 0.265, while distance alone reaches 0.622. The tuned model is slightly ahead of the revision-3 model (+0.035, +0.004 to +0.067), but with both below a coin flip the difference has no practical meaning. Even the "which part of the region burns" signal, strong within a fire, did not carry over from Eaton to Palisades; Park (revision 5, trained on both fires) is the first test where it did.

The tables below are printed by `scripts/active_fire/r4_tables.py` from `r4_dins.json` and `r4_regional.json`.

### Palisades development (out-of-fold)

| Model | Inspected: AUC [95% CI] | Inspected: Recall@10% | Regional: AUC [95% CI] | Regional: Recall@10% |
|---|---|---|---|---|
| Tuned LightGBM, all features (R4-LGBM) | 0.665 [0.61, 0.73] | 0.134 | 0.947 [0.92, 0.97] | 0.506 |
| Boosted, SD + new features (R4-HGB) | 0.636 [0.58, 0.71] | 0.128 | 0.941 [0.91, 0.96] | 0.486 |
| Boosted, static + dynamic (SD, revision 3) | 0.629 [0.57, 0.71] | 0.114 | 0.938 [0.91, 0.96] | 0.477 |
| Boosted, static only (S) | 0.635 | 0.131 | 0.912 | 0.453 |
| Distance to known fire (unfitted) | 0.466 [0.41, 0.51] | 0.082 | 0.622 [0.49, 0.72] | 0.137 |
| **Primary: R4-LGBM − SD** | +0.036 [-0.002, +0.072] (P>0 0.97) | +0.020 [-0.015, +0.037] (P>0 0.85) | +0.008 [+0.004, +0.014] (P>0 1.00) ✔ | +0.029 [+0.012, +0.058] (P>0 1.00) ✔ |
| R4-HGB − SD | +0.007 [-0.016, +0.027] (P>0 0.78) | +0.014 [-0.007, +0.022] (P>0 0.82) | +0.003 [-0.003, +0.010] (P>0 0.84) | +0.009 [-0.018, +0.038] (P>0 0.78) |
| Distance − SD | -0.163 [-0.284, -0.095] (P>0 0.00) | -0.032 [-0.096, -0.011] (P>0 0.00) | -0.317 [-0.452, -0.209] (P>0 0.00) | -0.340 [-0.599, -0.180] (P>0 0.00) |
| R4-LGBM − Distance | +0.199 [+0.135, +0.312] (P>0 1.00) ✔ | +0.052 [+0.034, +0.096] (P>0 1.00) ✔ | +0.325 [+0.217, +0.459] (P>0 1.00) ✔ | +0.368 [+0.208, +0.633] (P>0 1.00) ✔ |

Rows: Inspected 41,536 rows (8,300 buildings, 17 eligible issue times); Regional 205,720 rows (19,524 buildings, 17 eligible issue times). ✔ marks an interval whose lower bound is above zero.

### Ablation (revision-3 HGB settings, one family removed at a time)

| R4-HGB variant | Inspected: AUC | Inspected: change vs all | Regional: AUC | Regional: change vs all |
|---|---|---|---|---|
| All new features | 0.636 | — | 0.941 | — |
| Without F1 vegetation | 0.636 | -0.000 | 0.938 | -0.003 |
| Without F2 neighbours | 0.637 | +0.001 | 0.940 | -0.001 |
| Without F3 fire geometry | 0.645 | +0.009 | 0.940 | -0.001 |
| Revision-3 SD (no new features) | 0.629 | -0.007 | 0.938 | -0.003 |

A negative change means the family helped (removing it lowered the AUC).

### Tuned settings per outer fold (25 TPE trials, inner GroupKFold(3))

| Population | Fold | Inner AUC | Leaves | Learning rate | Trees | Min leaf | Subsample | Column share | L2 |
|---|---|---|---|---|---|---|---|---|---|
| Inspected | 1 | 0.650 | 62 | 0.011 | 541 | 163 | 0.80 | 0.94 | 8.29 |
| Inspected | 2 | 0.682 | 45 | 0.018 | 426 | 41 | 0.66 | 0.56 | 6.56 |
| Inspected | 3 | 0.628 | 53 | 0.029 | 647 | 28 | 0.86 | 0.57 | 9.45 |
| Inspected | 4 | 0.664 | 60 | 0.080 | 776 | 285 | 0.85 | 0.67 | 3.97 |
| Inspected | 5 | 0.632 | 28 | 0.037 | 407 | 387 | 0.64 | 0.60 | 1.61 |
| Regional | 1 | 0.938 | 47 | 0.044 | 504 | 55 | 0.66 | 0.52 | 4.24 |
| Regional | 2 | 0.947 | 47 | 0.027 | 752 | 91 | 0.87 | 0.54 | 8.28 |
| Regional | 3 | 0.940 | 54 | 0.045 | 616 | 69 | 0.82 | 0.59 | 9.83 |
| Regional | 4 | 0.934 | 43 | 0.041 | 532 | 338 | 0.87 | 0.68 | 4.37 |
| Regional | 5 | 0.956 | 55 | 0.020 | 422 | 324 | 0.67 | 0.62 | 0.57 |

### Pooled AUC by hours until the building was inside the detected area

| Population | Hours | Rows | R4-LGBM | SD | Distance |
|---|---|---|---|---|---|
| Inspected | 0-3h | 16,839 | 0.756 | 0.723 | 0.474 |
| Inspected | 3-12h | 17,787 | 0.681 | 0.646 | 0.526 |
| Inspected | >12h_or_never | 5,679 | 0.630 | 0.588 | 0.537 |
| Regional | 0-3h | 39,990 | 0.918 | 0.899 | 0.583 |
| Regional | 3-12h | 45,281 | 0.906 | 0.896 | 0.582 |
| Regional | >12h_or_never | 62,411 | 0.982 | 0.976 | 0.509 |

### Eaton second look (exploratory: trained on all Palisades)

| Model | Inspected: AUC [95% CI] | Inspected: Recall@10% | Regional: AUC [95% CI] | Regional: Recall@10% |
|---|---|---|---|---|
| Tuned LightGBM, all features (R4-LGBM) | 0.594 [0.52, 0.64] | 0.117 | 0.660 [0.60, 0.71] | 0.206 |
| Boosted, SD + new features (R4-HGB) | 0.597 [0.53, 0.64] | 0.123 | 0.713 [0.65, 0.80] | 0.241 |
| Boosted, static + dynamic (SD, revision 3) | 0.583 [0.52, 0.63] | 0.125 | 0.710 [0.64, 0.80] | 0.206 |
| Boosted, static only (S) | 0.589 | 0.134 | 0.330 | 0.043 |
| Distance to known fire (unfitted) | 0.565 [0.50, 0.64] | 0.094 | 0.657 [0.58, 0.75] | 0.166 |
| **Primary: R4-LGBM − SD** | +0.010 [-0.024, +0.043] (P>0 0.70) | -0.008 [-0.038, +0.013] (P>0 0.20) | -0.050 [-0.132, -0.010] (P>0 0.01) | +0.000 [-0.064, +0.041] (P>0 0.51) |
| R4-HGB − SD | +0.014 [-0.023, +0.045] (P>0 0.74) | -0.002 [-0.026, +0.016] (P>0 0.38) | +0.003 [-0.012, +0.017] (P>0 0.65) | +0.035 [+0.007, +0.054] (P>0 0.98) ✔ |
| Distance − SD | -0.018 [-0.091, +0.094] (P>0 0.43) | -0.031 [-0.059, +0.048] (P>0 0.12) | -0.052 [-0.145, +0.036] (P>0 0.14) | -0.040 [-0.134, +0.126] (P>0 0.37) |
| R4-LGBM − Distance | +0.029 [-0.075, +0.088] (P>0 0.65) | +0.023 [-0.058, +0.043] (P>0 0.77) | +0.002 [-0.074, +0.061] (P>0 0.43) | +0.040 [-0.124, +0.123] (P>0 0.64) |

Rows: Inspected 55,264 rows (10,256 buildings, 10 eligible issue times); Regional 421,042 rows (34,009 buildings, 10 eligible issue times). ✔ marks an interval whose lower bound is above zero.

### Reverse transfer (exploratory: trained on Eaton, scored on Palisades)

| Model | Inspected: AUC [95% CI] | Inspected: Recall@10% | Regional: AUC [95% CI] | Regional: Recall@10% |
|---|---|---|---|---|
| Tuned LightGBM, all features (R4-LGBM) | 0.431 [0.38, 0.49] | 0.074 | 0.479 [0.36, 0.60] | 0.063 |
| Boosted, SD + new features (R4-HGB) | 0.452 [0.40, 0.51] | 0.074 | 0.430 [0.33, 0.54] | 0.053 |
| Boosted, static + dynamic (SD, revision 3) | 0.463 [0.39, 0.54] | 0.079 | 0.444 [0.35, 0.55] | 0.057 |
| Boosted, static only (S) | 0.471 | 0.078 | 0.265 | 0.043 |
| Distance to known fire (unfitted) | 0.466 [0.41, 0.51] | 0.082 | 0.622 [0.49, 0.72] | 0.137 |
| **Primary: R4-LGBM − SD** | -0.032 [-0.087, +0.019] (P>0 0.13) | -0.004 [-0.013, +0.005] (P>0 0.16) | +0.035 [+0.004, +0.067] (P>0 0.99) ✔ | +0.007 [-0.000, +0.017] (P>0 0.97) |
| R4-HGB − SD | -0.012 [-0.063, +0.036] (P>0 0.32) | -0.004 [-0.009, +0.003] (P>0 0.13) | -0.014 [-0.044, +0.006] (P>0 0.10) | -0.004 [-0.011, -0.001] (P>0 0.01) |
| Distance − SD | +0.003 [-0.111, +0.089] (P>0 0.47) | +0.003 [-0.034, +0.021] (P>0 0.50) | +0.178 [-0.046, +0.356] (P>0 0.94) | +0.081 [-0.014, +0.152] (P>0 0.94) |

Rows: Inspected 41,536 rows (8,300 buildings, 17 eligible issue times); Regional 205,720 rows (19,524 buildings, 17 eligible issue times). ✔ marks an interval whose lower bound is above zero.

**Rebuild notes.**

- The rebuild reproduces the revision-3 counts exactly: 41,536 inspected and 205,720 regional
  Palisades rows (8,300 and 19,524 homes, 17 eligible hours); 55,264 and 421,042 Eaton rows
  (10,256 and 34,009 homes, 10 eligible hours).
- The Microsoft footprint fallback was not reachable, so about 12% of DINS records have no
  footprint area (registered beforehand): the boosted models route the missing value
  natively, the logistic models use the median. Refitted on the rebuild, every
  revision-3 Palisades AUC matches the published table within 0.001 except the boosted
  static model on inspected homes (0.635 vs 0.629). On Eaton the refitted revision-3 models
  give 0.583 (boosted SD) and 0.589 (boosted static) against the registered 0.575 and 0.578;
  the registered test numbers stand.
- Stage 1 (the Farajpoor replication) was not re-run; no later stage depends on it.
- LightGBM runs with `deterministic=True` and `force_col_wise=True`. After a machine restart,
  a re-run fold reproduced its tuned settings and inner score exactly.

## Revision 5 — the Park Fire as a clean third test (2026-12-10)

Registered in docs/PREREGISTERED_EVALUATION_PROTOCOL.md (revision 5, 2026-12-09; amendment 1
`53b3685`, amendment 2 `36d08c5`) before any Park input was processed and before any Park
outcome was computed. Models were fitted on the at-risk rows of Palisades and Eaton only
(issue key = fire and hour), frozen under `outputs/active_fire/models_r5/` with SHA-256
checksums, and `scripts/active_fire/park_test.py score` scored Park once; it refuses to run
again. Report: `reports/active_fire/park_test.json` (local).

**The fire and its data.** Park Fire (`2024-CABTU-013761`, Butte and Tehama counties),
discovered 2024-07-24 21:52:43 UTC. 37 hourly issues from 22:00 on 24 July to 10:00 on
26 July UTC (3 PM on 24 July to 3 AM on 26 July, Pacific time).

| Item | Park |
|---|---|
| DINS records / residential | 2,102 / 1,097 (1,095 in the dataset) |
| Inspected population | 1,095 homes, 40,515 home-hour rows |
| Regional population | 5,378 homes (4,283 uninspected footprints added), 198,986 rows |
| Detections attributed | GOES-18 15,405; VIIRS NOAA-21 4,010; NOAA-20 3,308 |
| First detection | GOES-18, observed 21:57:36, available 21:59:11 UTC |
| Median latency | GOES 1.6 min, VIIRS 44 min |
| Homes never inside the detected area | 305 of 1,095 |
| NAIP 2024 tiles used | 118 of 121 catalogue items, flown 3–20 July 2024; 541 1-km tiles read |

**Deviations, all registered before any outcome was read.**

- *Footprints traced after the fire (amendment 1).* About half of the USA Structures
  footprints in the area were traced from imagery dated 8 August to 27 September 2024, after
  ignition, and they sit among the pre-fire ones. Only footprints with an imagery date before
  ignition are used: 5,348 kept in the labelled area (5,904 kept, 5,023 dropped in the regional
  area). As a result 782 of the 1,097 residential DINS homes (71%) have no pre-fire footprint
  and no footprint area; the boosted models route the missing value natively. A footprint-free
  secondary (no footprint area, building distances or counts, no F2 neighbour features) was
  registered for this reason.
- *No Microsoft fallback.* The Microsoft footprint host was not reachable from this machine;
  no other source was tried.
- *Three NAIP tiles flown after ignition (amendment 2).* Tiles flown 26 August 2024 lie under
  102 regional homes. They are excluded from the mosaic (`OBJECTID NOT IN (9342, 9344, 9376)`),
  and vegetation is computed tile by tile from each tile's 3×3 neighbourhood. 38 homes have no
  pre-fire pixel in a vegetation ring and keep a missing value.
- *Coordinates* stay in UTM zone 11 (registered: scale error below 0.2% at 121.8° W).

**Answer.** Scored once on 2026-12-10 at 02:49 UTC with models frozen at 00:38 UTC (manifest
SHA-256 `6b0abc6a…423c`). All 37 hourly issues were eligible in both populations.

- **Primary (inspected homes): not supported.** The tuned model and the revision-3 model both
  rank Park's inspected homes *below* chance: mean AUC 0.338 vs 0.317, difference +0.021
  (−0.015 to +0.061; ahead in 87% of resamples). By the registered rule this is a null, and
  neither model is useful here.
- **Against distance (registered secondary, inspected): clearly worse.** Ranking homes by
  distance to the detected fire gives 0.622, and the tuned model trails it by −0.284 (−0.412 to
  −0.137). Recall@10%: 0.027 vs 0.027 for the two models (difference −0.0005, −0.018 to +0.032)
  and 0.134 for distance.
- **Footprint-free check (registered secondary, inspected).** Without any footprint-based
  input, both models move up to chance: 0.524 (tuned) vs 0.480 (revision 3), difference +0.044
  (−0.007 to +0.098), not supported. The footprint-based inputs are what push the full models
  below chance; 72% of inspected Park homes have no pre-fire footprint area.
- **All homes in the area (registered secondary): supported.** With every residential
  building counted, the tuned model is clearly ahead: 0.929 vs 0.888, difference +0.040 (+0.020
  to +0.060), and it catches more destroyed homes in its top 10% (0.657 vs 0.549, difference
  +0.108, +0.022 to +0.169). Without footprint inputs the gap widens: 0.934 vs 0.836, +0.098
  (+0.065 to +0.135). Distance ranks this population below chance (0.373), so the learned
  models beat it by +0.555 (+0.462 to +0.647).
- **By hours to arrival (registered secondary, inspected).** No model is above chance within
  3 hours of arrival (tuned 0.494, revision 3 0.441, distance 0.454) or at 3–12 hours (0.513,
  0.442, 0.433). Distance carries its edge only for homes the fire reaches after 12 hours or
  never (0.583 vs 0.300 and 0.293).

| Park, mean per-issue AUC (37 issues) | Inspected homes | All homes in the area |
|---|---|---|
| Tuned model (R5-LGBM) | 0.338 | **0.929** |
| Revision-3 model (SD-HGB) | 0.317 | 0.888 |
| Static only (S-HGB) | 0.303 | 0.665 |
| Distance to the detected fire | **0.622** | 0.373 |
| Tuned, footprint-free | 0.524 | 0.934 |
| Revision-3, footprint-free | 0.480 | 0.836 |

**Why the inspected-home models reverse (diagnostic after the test; it does not change it).**
Building density points in opposite directions on the two coasts. Among inspected homes, the
distance to the nearest building separates destroyed from surviving homes with AUC 0.710 on
Palisades and 0.554 on Eaton (closer neighbours, more destruction: a dense urban
conflagration), but 0.437 on Park, where the destroyed homes were rural and spread out. Footprint
coverage adds to this: footprint area is missing for 6% of LA inspected homes and is
uninformative there (AUC 0.50), but missing for 72% of Park's, and those homes were destroyed
less often (30% vs 51%). Models trained on the two LA fires learn the LA pattern and apply it
backwards on Park.

**What it means.** Park repeats the Eaton result on a cleaner test, in a different landscape:
fire information plus pre-fire building data can say **which part of a region** will burn
(0.93 on a fire the models never saw), but **not which inspected home inside the burn area**
will be lost. There, the learned building patterns do not transfer between fires, and plain
distance to the fire is the better of the tested rankings.

## Why the static models reverse

These diagnostics were computed after the test; they do not change it. Pooled univariate AUCs
on the regional population, Palisades vs Eaton:

| Feature | Palisades | Eaton |
|---|---|---|
| Elevation | 0.32 | 0.97 |
| Distance to wildland fuel | 0.55 | 0.29 |
| Downwind cosine | 0.80 | 0.45 |
| Building gust | 0.63 | 0.81 |

In the Palisades region, destroyed homes are lower than the unburned ones. In the Eaton
region, they are higher, in the Altadena foothills above flat, unburned Pasadena. A static
model fitted on one fire learns where that fire burned. Downwind alignment was strongly
informative in Palisades but not in Eaton, where much of the unburned area also lay
downwind of the origin.

## Interpretation and limits

1. **Inspected buildings are the hard question.** Inside the area that burns, survival
   depends on things these inputs do not observe: construction, defensible space,
   firefighting, and ember exposure at the scale of a single house. The same conclusion
   came from Syphard & Keeley (2019) and Zamanialaei (2025).
2. **The regional result depends on an assumption.** It treats every uninspected footprint
   as not destroyed. It mostly measures which neighbourhoods the fire reached, and plain
   distance to the detected fire does nearly as well on Eaton.
3. **The data are coarse.** GOES pixels are 2–3 km wide, VIIRS passes are a few times a
   day, and no perimeter, aerial infrared or field report was used. Operational agencies
   would have more.
4. **Evidence is thin.** There are two fires, with one test fire and ten eligible test hours.
   Development used one fire, and the static features are not portable between fires.
5. **Labels and rights are unchanged.** Labels are DINS inspection categories with the
   noise measured in Phase 3. DINS reuse terms remain unconfirmed, so predictions, maps and
   app screenshots stay local.

## Reproduce

Every stage in one command (each heavy step under the memory cap; `--serve` opens the app at
the end; drop `--skip-fetch` on a machine without the inputs):

```bash
.venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
```

The same steps one by one:

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/fetch_inputs.py goes viirs hrrr footprints perimeter terrain landfire
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/build_dataset.py
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/build_dataset.py --population regional
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage1_static.py
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage3_dynamic.py --population dins
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage3_dynamic.py --population regional
```

`scripts/active_fire/eaton_test.py` refuses to run again once its report exists.

Revision 4 (features, then models; the tables are printed from the reports):

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/build_r4_features.py
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage_r4.py --population dins
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage_r4.py --population regional
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/r4_secondary.py --population dins
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/r4_secondary.py --population regional
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/r4_tables.py
```

To view everything in the local-only app (replay, results, data, about):

```bash
.venv/bin/python scripts/run_app.py
```
