# Preregistered evaluation protocol — revision 1

Registered before any training in this continuation. Existing Phase 2 QC remains immutable.
Gate used this session: **D, synthetic software smoke tests only**. Real training count = 0.
The 11 accepted destroyed-only Eaton examples are ineligible as a classifier training set.
Changes to this protocol require a new dated revision before new scientific experiments.

## Eligibility and labels

Real records require accepted identity, image/mask/CRS validity, measured acceptable local
registration, source-specific documented training use and at least two supported classes in
training and validation. Review/rejected, unknown/unclassified and duplicate building-event
records are excluded from training. All original source labels remain stored. LA DINS five
classes and xBD's four JDS classes are separate taxonomies. xBD no-damage/minor-damage/
major-damage/destroyed are 0/1/2/3; un-classified is excluded. Structure type is unknown when
the external release does not supply it. DINS affected has no automatic xBD equivalent.

Five DINS classes remain preferred. Three-class pooling loses affected/minor/major distinctions;
binary pooling loses severity and can hide severe non-destroyed false negatives. Neither is
authorized by this protocol without a documented source-aware revision and adequate support.

## Splits and leakage control

Preferred future real protocol: external wildfire events for development; a separate external
event for validation/calibration; untouched Eaton and Palisades final evaluations only after
accepted class support exists. Candidate xBD events are santa-rosa-wildfire and socal-fire,
verified against the actual downloaded release before assigning anything. No real event has
been assigned to training, validation or test in this session. With only two external events,
use externally fixed settings and leave-one-event-out exploratory transfer; do not invent a
third independent event. LA test data never select hyperparameters, ratios or review thresholds.

Every fire, tile, overlapping crop group and building belongs to one split. Spatial bounds
in a common CRS are checked for cross-split overlap. Duplicate image content across splits
is rejected. Synthetic events smoke_train/smoke_val/smoke_test are artificial, disjoint and
never represented as external wildfire data. Synthetic metrics are debugging evidence only.

## Model selection and metrics

Use seed 17; initially 224 px, AdamW, learning rate 0.001, at most 30 epochs, patience 5.
Select highest validation macro F1, then lower validation NLL on an exact tie. Fix thresholds
and select the best checkpoint before touching final tests. Majority and stratified baselines
use training labels only. Compare post-only, pre-only, absolute difference and shared-backbone
Siamese models on identical eligible rows and splits. ResNet-18 first; EfficientNet-B0 and
MobileNetV3-small follow without a large search. Pretrained weights are optional, explicitly
configured and require source/license provenance; smoke tests use no pretrained weights.

Primary metric: macro F1 over supported classes, with class supports and absent classes
explicit. Secondary: weighted F1, balanced accuracy, per-class precision/recall/F1, confusion
matrix, destroyed/severe recall and false-negative rate, one-vs-rest AUROC/AP when defined,
multiclass Brier score, ECE (15 equal-width bins), NLL and event/type counts. Undefined metrics
are null with reasons, not substituted zeros. Severe class indices must be declared per task.
No accuracy claim is supported by this session's synthetic runs.

## Calibration, ablations and stopping

Reserve an event-disjoint validation/calibration group; never fit temperature on final tests.
If calibration would reuse model-selection data, identify this limitation and do not call
the estimate independent. Temperature minimizes NLL; assess reliability/Brier/ECE on untouched
data. No LA temperature is fitted now. Review triggers include low probability, high entropy,
poor/unknown alignment, unresolved association, missing/poor imagery and illustrative high loss.

Ablations change one factor: mask, NASA context (only if pre-cutoff/permitted), structure type,
registration, context padding, CE versus focal/class weighting versus balanced sampling.
Do not combine weighting and sampling without a separate prespecified comparison. Report
per-event/per-class/type counts and clustered event/tile bootstrap intervals only when enough
independent groups exist. Stop scientific training if rights, leakage, QC or class support fails.

## Efficiency

Measure warmup + repeated synchronized CUDA timings: median/p10/p90 batch-1 model latency,
practical-batch throughput, file-loading plus preprocessing plus model latency separately,
parameter counts, serialized state-dict bytes, allocated/reserved peak GPU memory, image size,
precision, batch size, software/device, epoch and total training times. Benchmark random-weight
architectures explicitly as engineering measurements; no accuracy-efficiency frontier is
possible without valid accuracy. Future selection: among models within 0.02 validation macro
F1 of the best and satisfying the preregistered severe-recall constraint, choose lowest median
batch-1 latency. The severe-recall constraint requires domain-expert approval before real runs.

## Claims

No Palisades accuracy, LA damage-class performance, calibrated confidence or actual dollar
loss is reported. Hidden interior damage, timing, source/season/view differences, correlated
references, label definitions, missing structures and selected neighborhoods limit inference.

# Revision 2 — Phase 3 (registered 2026-11-05, before rounds R2–R6)

Revision 1 assumed external xBD development events and no LA training. Phase 3 follows the
user-authorized design in DECISIONS D021–D024 instead. Round 1 (binary, seed 17: post-only,
difference, Siamese ResNet-18 and the majority/stratified baselines) was run before this
revision was written; its settings are the ones registered here, unchanged.

- **Data and splits.** `emberestimate-palisades-v0.3`, variant `uniform_naip` (NAIP 2024 pre,
  Maxar post) for training/validation/test; 937.5 m imagery blocks are the split unit, the
  Maxar-pre zone is test-only, and a 50 m cross-split buffer is excluded. Training eligibility
  is tier_A + tier_B (D023a/D024). Test eligibility is always tier_A + tier_B, so ablations are
  compared on identical rows. Eaton (`emberestimate-eaton-v0.1`, same pipeline) is a
  cross-event test only and never selects anything.
- **Targets.** Binary destroyed vs not, and 3-class no_damage / damaged (Affected + Minor +
  Major) / destroyed, derived from the original DINS strings, which stay stored. Five-class
  DINS remains unmodelled: Minor and Major have too few test examples for stable estimates.
  The severe class is destroyed in both tasks.
- **Training.** ImageNet weights (hashes in TRAINING_ENVIRONMENT.md), 224 px at 0.305 m,
  footprint mask as a fourth input channel, train-only augmentation, inverse-sqrt class
  weights, AdamW 3e-4 / 1e-4, cosine, ≤ 30 epochs, early stopping on validation macro-F1
  (patience 5). Paired models share convolution weights and use separate BatchNorm for pre and
  post (shared BatchNorm is reported once as a defect ablation). Seeds 17, 23, 42.
- **Selection and calibration.** Checkpoints, temperatures and the final model are chosen on
  validation only; each test set is evaluated once per final configuration. Validation is
  Palisades blocks, not an independent event, so calibration is in-event (limitation).
  Final model: best mean validation macro-F1; among configurations within 0.005 of it, the one
  with the lowest median batch-1 latency (user decision replacing revision 1's 0.02 rule; no
  expert-approved severe-recall constraint exists, so destroyed recall is reported, not used).
- **Metrics.** Revision 1's list, plus 95% percentile intervals from resampling blocks; paired
  model comparisons use the same resampled blocks for both models.
- **Claims.** Results describe DINS-label agreement on these two January 2025 fires at the
  stated imagery; they are not insurance, engineering or appraisal assessments.

# Revision 3 — Phase 4 active-fire forecasting (registered 2026-11-30)

Registered after the Stage 2 timing audit (which used Palisades outcomes only for the
feasibility count) and **before** any Phase 4 model was fitted or any Eaton outcome was read.
Revisions 1–2 continue to govern the Phase 3 imagery classifiers.

- **Question.** At an issue time *t*, among residential buildings not yet inside the fire
  area known at *t*, do forecast-time fire and wind features improve the ranking of eventual
  DINS destruction over pre-fire building and terrain features alone?
- **Fire roles (user decision 2026-11-30).** Palisades is development (all fitting, features,
  hyperparameters and any amendment). Eaton is the test fire, scored **once**. Phase 3 already
  read Eaton's DINS labels for the imagery classifier; Eaton is therefore "scored once for
  forecasting", not "never seen".
- **Population.** DINS records, structure types starting with Single Family Residence, Multi
  Family Residence, Mixed Commercial/Residential or Mobile Home; Inaccessible excluded. Label:
  Destroyed (>50%) = 1, every other DINS damage class = 0. DINS inspects buildings in and near
  the burned area, so results are conditional on inspection (limitation).
- **Issue times.** Hourly, from the first full hour after discovery (WFIGS) for 36 hours.
- **Information rule.** At *t*, only detections whose NOAA archive creation time is ≤ *t*
  (GOES-18 FDC CONUS, VIIRS I-band enterprise active fires from S-NPP, NOAA-20 and NOAA-21),
  attributed to the fire by causal clustering from the seed, and the latest HRRR run
  initialised ≤ *t* − 2 h (10 m wind and gust, leads 3/5/7 h). No perimeter, no post-fire
  imagery, no DINS construction fields, no assessor data, no outcome of any other building.
- **At-risk set (primary).** Buildings outside every known GOES fire-pixel footprint and more
  than one pixel radius from every known VIIRS detection. Sensitivity: VIIRS-only rule.
- **Features.** Static (portable, identical for both fires): footprint area, nearest-building
  distance, building counts within 30/100/300 m (ORNL/FEMA USA Structures), elevation, slope,
  100 m slope, 300 m TPI, northness, eastness (3DEP 10 m), distance to wildland fuel and
  wildland fuel share in 0–30/30–100/100–300 m rings (LANDFIRE LF2024 FBFM40). Dynamic:
  log distance to the known fire area, log distance to fire detected in the last 2 h, approach
  rate over 3 h, downwind cosine from the nearest recent detection, a downwind-weighted
  exposure sum (1.5 km scale), front wind speed, building gust, hours since discovery,
  VIIRS-seen flag.
- **Models (fixed in advance, no tuning).** Logistic regression (median imputation, log1p of
  distances/counts/areas, standardisation, C = 1); histogram gradient boosting (depth 4,
  learning rate 0.05, 300 iterations, L2 1.0). Feature sets: S (static), D (dynamic), SD (both).
  Baselines: prevalence and the unfitted distance ranking (−distance to the known fire area).
- **Development evaluation.** Five-fold GroupKFold over 937.5 m blocks (all issue times of a
  building in the same fold); out-of-fold scores. Also a building-level static replication
  against the published Farajpoor feature table (reference: spatial AUC 0.756 logistic,
  0.753 XGBoost); gate: ≥ 95% of buildings matched and our replication within the published
  standard deviation.
- **Metrics.** Per eligible issue time (≥ 50 destroyed and ≥ 50 not destroyed in the at-risk
  set): ROC-AUC, average precision, Recall@10% (share of later-destroyed at-risk buildings in
  the top 10% of scores), Brier score, calibration slope. **Primary:** the mean ROC-AUC over
  eligible issue times, SD-logistic minus S-logistic, on Eaton, with a 95% interval from 1,000
  resamples of 937.5 m blocks (same resample for both models). Supported claim: interval
  above 0. Secondary: the same for HGB, Recall@10%, Brier, comparison with the distance
  ranking, results by hours until the building was first inside the detected fire area.
- **Test procedure.** Final models are refitted on all Palisades at-risk rows and applied to
  Eaton once; a lock file prevents a second scoring. Every number is reported, including a
  null or negative result.

## Revision 3, amendment 1 (2026-11-30, after Palisades development, before any Eaton score)

Palisades development showed that within the DINS-only population the unfitted distance
ranking is below chance (mean AUC 0.47) and dynamic features add little (SD − S logistic
+0.006, 95% interval −0.010 to +0.022). DINS inspects buildings in and near the area that
eventually burned, so distance cannot be protective inside that population. One **secondary**
population is added; the primary analysis is unchanged.

- **Regional population.** DINS residential records plus ORNL/FEMA USA Structures footprints
  with OCC_CLS = Residential, area ≥ 60 m² (the D024 small-structure threshold), not associated
  with any DINS record and more than 15 m from every DINS point, inside the fixed footprint
  query box (DINS extent + 600 m). Uninspected buildings are labelled not destroyed, on the
  assumption that DINS inspected every destroyed structure; this assumption is a limitation.
- Same issue times, information rule, at-risk rule, features, fixed models, folds and
  metrics. The regional analysis is reported next to the primary result for Palisades
  (development, out-of-fold) and Eaton (test, scored once).

# Revision 4 — stronger forecasting models (registered 2026-12-09)

Registered **before** any revision-4 feature was computed and before any revision-4 model was
fitted. Revision 3 is closed: Eaton was scored once on 2026-11-30 and its primary hypothesis was
not supported. Revision 4 is a new development study; it does not re-open revision 3.

- **Question.** Do (F1) higher-resolution pre-fire vegetation, (F2) neighbourhood fire-spread
  features and (F3) fire-geometry features, with (L) a tuned gradient-boosting learner, improve
  the hourly ranking of later-destroyed homes over the revision-3 SD-HGB model?
- **Fires.** Palisades is development: out-of-fold scores from the same five GroupKFold splits
  over 937.5 m blocks. **Eaton is exploratory only** ("second look"): it was already used once
  for forecasting, so no Eaton number under revision 4 is a confirmatory test.
- **Rebuild.** All inputs were re-downloaded on 2026-12-09. The Microsoft footprint fallback was
  not reachable from the rebuild machine, so DINS records without an ORNL/FEMA footprint (about
  12%) have no footprint area (median-imputed). The revision-3 models are recomputed on this
  rebuild and serve as the baseline, so both arms see identical data.
- **Unchanged.** Populations (inspected primary, regional secondary), labels, issue times,
  information rule, at-risk rule, eligibility (≥ 50 destroyed and ≥ 50 not destroyed at risk),
  metrics and the block bootstrap.
- **F1 vegetation (USDA NAIP 2024, four bands, read at 2.5 m; flown May 2024, pre-fire).**
  Mean NDVI and share of pixels with NDVI > 0.3 in a 0–30 m disc and a 30–100 m ring around the
  building point: `ndvi_r0_30`, `ndvi_r30_100`, `veg_r0_30`, `veg_r30_100`.
- **F2 neighbourhood fire** (from the reached flags of the regional building set, which depend
  only on detections available at *t*): `reached_r100` (other buildings within 100 m inside the
  known fire area), `reached_share_r300` (share within 300 m), `log_d_reached` (log1p distance
  to the nearest reached building; 20 km if none), `newly_reached_r500` (buildings within 500 m
  reached at *t* but not at *t* − 2 h).
- **F3 fire geometry** (detections available at *t*; HRRR wind at the building from the same
  run as revision 3): `log_fire_points` (log1p of distinct GOES footprints plus VIIRS points),
  `upwind_points_3km` (detection points — VIIRS points and GOES pixel centres — within 3 km and
  within ±45° of the upwind direction at the building), `along_wind_m` and `cross_wind_m` (the
  offset from the nearest detection point to the building, projected on the building's
  downwind direction and on its perpendicular).
- **Models.** *R4-HGB*: revision-3 HGB hyperparameters on SD + F1 + F2 + F3 (isolates the data
  effect). *R4-LGBM* (primary candidate): LightGBM on the same features, tuned by nested
  cross-validation — inside each outer training split, an inner GroupKFold(3) over blocks and
  25 Optuna TPE trials (seed 0) maximising the mean per-issue AUC over inner-validation issues
  with ≥ 20 destroyed and ≥ 20 not destroyed. Search space: num_leaves 8–64, learning_rate
  0.01–0.1 (log), n_estimators 100–800, min_child_samples 20–400 (log), subsample 0.6–1.0
  (bagging every iteration), colsample_bytree 0.5–1.0, reg_lambda 0–10.
  Ablations (reported, never used for selection): R4-HGB without F1, without F2, without F3.
- **Primary.** Palisades, inspected population, out-of-fold: mean per-issue ROC-AUC of R4-LGBM
  minus revision-3 SD-HGB, 95% interval from 1,000 block resamples (same resample for both).
  Supported if the interval is above 0. **Secondary:** R4-HGB − SD-HGB, R4-LGBM − distance
  ranking, Recall@10%, the regional population.
- **Exploratory.** Final hyperparameters come from running the same tuner once on all Palisades
  blocks; the final model is refitted on all Palisades at-risk rows and scored on Eaton
  (labelled "second look"). Reverse transfer (train on Eaton, score Palisades) is also reported.
- **Stopping rule.** No feature family or learner beyond those listed is added under revision 4;
  anything else is post hoc and labelled so. Every number is reported, including nulls.

# Revision 5 — a third fire as a clean test (registered 2026-12-09)

Registered **before** any Park Fire input was downloaded or processed, before any Park feature
existed and before any model saw Park data. Known beforehand: only the public DINS damage-class
counts of the whole incident (713 destroyed, 1,322 no damage, all structure types), the WFIGS
discovery time and origin, and the NAIP and LANDFIRE catalogue metadata listed below.
Revisions 3 and 4 are closed and are not re-opened.

- **Question.** Trained on both January 2025 Los Angeles fires, does the revision-4 tuned model
  rank the later-destroyed homes of a new, never-used fire better than the revision-3 SD-HGB
  model trained on the same rows?
- **Test fire.** Park Fire (`2024-CABTU-013761`, Butte and Tehama counties), discovered
  2024-07-24 21:52:43 UTC (WFIGS `attr_FireDiscoveryDateTime`); seed for the causal detection
  clustering at the WFIGS initial location (39.818579, −121.802601). Labels from the public
  layer `DINS_2024_Park_Public_View`; residential types, the destroyed definition and the
  inaccessible exclusion are those of revision 3. Park is scored **once**, by
  `scripts/active_fire/park_test.py`, which refuses to run again once its report exists. Every
  later Park number is exploratory.
- **Training rows.** All at-risk rows of Palisades and Eaton (inspected population for the
  primary, regional population for the secondary). Per-issue metrics and inner-validation
  eligibility use the issue key (fire, issue time), so the two LA fires' overlapping hours are
  never pooled into one issue.
- **Models.** *R5-LGBM*: LightGBM on SD + F1 + F2 + F3, hyperparameters from the revision-4
  tuner run once on the pooled LA rows (inner GroupKFold(3) over 937.5 m blocks, 25 Optuna TPE
  trials, seed 0, same search space and objective), refitted on all pooled rows. *R5-SD*:
  revision-3 HGB settings on SD, same rows. *R5-S*: revision-3 HGB on the static set (context).
  *Distance*: the unfitted distance ranking. All are frozen before the Park score.
- **Primary.** Park, inspected population: mean per-issue ROC-AUC of R5-LGBM minus R5-SD over
  eligible issue times (≥ 50 destroyed and ≥ 50 not destroyed at risk), 95% interval from 1,000
  resamples of 937.5 m blocks (same resample for both, seed 4). Supported if the interval is
  above 0. If fewer than 2 issue times are eligible, the primary is reported as not evaluable.
- **Secondary.** R5-LGBM − distance ranking; Recall@10%; the regional population (uninspected
  footprints counted as not destroyed, as in amendment 1); metrics by hours to arrival.
- **Adaptations for the new area, fixed now.** (1) Coordinates stay in UTM 11N: at 121.8° W the
  scale error is below 0.2% and grid north differs from true north by about 3°, which is
  accepted rather than re-projecting a second CRS through the pipeline. (2) Fuels from LANDFIRE
  **LF2023** FBFM40: LF2024 includes 2024 disturbances and would show the Park burn scar. (3)
  Vegetation from NAIP 2024, whose tiles over the area were flown 11–12 July 2024; the feature
  step checks every source tile's acquisition date against the discovery time and stops if
  any is later. (4) USGS 3DEP 1/3″ tiles covering the DINS extent + 1 km, mosaicked. (5) GOES-18
  FDCC from 2024-07-24 20:00 to 2024-07-26 12:00 UTC (the 37 hourly issues from 22:00 on
  24 July to 10:00 on 26 July need detections up to the last issue); VIIRS I-band granules over
  the area on 24–26 July; HRRR runs needed by those issues. (6) Footprints, terrain, fuels and
  the regional population use the DINS extent + 600 m, as for the LA fires.
- **Unchanged.** Features and their definitions, the information rule (inputs available at *t*
  only), the at-risk rule, metrics, the block bootstrap, and the HRRR rule (runs initialised
  ≤ *t* − 2 h).
- **Stopping rule.** No model, feature, hyperparameter or threshold changes after any Park
  outcome is computed. The dataset build for Park records no outcome statistics; outcomes are
  first read inside `park_test.py`. Every number is reported, including nulls.

## Revision 5, amendment 1 (2026-12-09, before any Park feature or outcome was computed)

Found while fetching the Park labels and footprints, before any Park dataset, feature, model
input or outcome statistic existed. Only footprint and label *locations and dates* were read.

- **Finding.** In the Park query box, 4,690 of the 10,038 ORNL/FEMA USA Structures footprints
  were traced from imagery dated 2024-08-08 to 2024-09-27, after the ignition. A building the
  fire destroyed can be missing from such a footprint layer, so footprint-derived inputs could
  carry the outcome. The footprints from post-fire imagery sit among the pre-fire ones across
  the whole area (699 of the 1,097 residential DINS records have one within 300 m), so no
  clean sub-area exists. The LA footprints are unaffected: all were traced before the LA
  ignitions (latest image dates 2022-11-19 for Palisades, 2024-09-25 for Eaton).
- **Change 1: pre-fire footprints only.** For Park, every footprint-derived input uses only
  footprints whose `IMAGE_DATE` is before the discovery time: the label-to-footprint
  association and `footprint_area_m2`, `nn_building_dist_m`, `bld_count_r30/r100/r300`, the
  uninspected footprints of the regional population, and therefore the F2 neighbour features.
  The dropped footprints are counted in the manifests and are never read.
- **Change 2: no Microsoft fallback.** The Microsoft footprint host is not reachable from the
  build environment (and its image dates are unknown, so it could not be shown to be
  pre-fire). Park records with no pre-fire footprint have a missing footprint area, the same
  rule as for the LA records without a footprint (clarified the same day, before any Park
  feature existed: the gradient-boosted models route missing values natively; median
  imputation applies only to the revision-3 logistic models). The shares are reported.
- **Added secondary: footprint-free check.** Because the pre-fire layer may miss buildings
  that existed at ignition, the two primary models are also refitted on the same pooled LA
  rows without any footprint-derived input (`footprint_area_m2`, `nn_building_dist_m`,
  `bld_count_r30/r100/r300` and the four F2 features). *R5-LGBM-noFP* reuses the R5-LGBM
  hyperparameters (no second tuning run); *R5-SD-noFP* uses the revision-3 HGB settings. Their
  difference on Park inspected homes is reported with the same bootstrap (seed 4), next to the
  primary. It is a robustness check and does not replace the primary.
- **Added guard.** The NAIP step reads every source tile's acquisition date from the image
  service catalogue and stops if any tile under the Park homes was flown after the discovery
  time (adaptation 3 of revision 5, now implemented for every fire).
- **Unchanged.** The primary, the models, the metrics, the bootstrap, the single-score rule and
  the stopping rule.

## Revision 5, amendment 2 (2026-12-10, before any Park F1 feature or outcome was computed)

- **Finding.** The NAIP guard of amendment 1 stopped the Park feature step: three 2024 NAIP
  quarter-quads in the Park area (`m_4012142_nw`, `m_4012142_sw`, `m_4012134_sw`) were flown on
  2024-08-26, after the ignition; all other 2024 tiles were flown before it. Within 150 m of
  them lie 102 Park homes of the regional population, 80 of them inspected (location counts
  only; no outcome was read).
- **Change.** Catalogue items flown at or after the discovery time are excluded from the NAIP
  mosaic rule (by object id, listed in the manifest), so those pixels are no data. The F1
  vegetation features already average over valid pixels only, so a home near an excluded
  tile gets the mean of its pre-fire pixels, and a home with no valid pixel within a ring gets
  a missing value (routed natively by the gradient-boosted models). The number of homes with
  partly or wholly missing F1 rings is reported. No 2022 imagery is mixed in.
- **Implementation detail (no effect on values).** F1 is computed one 1 km tile at a time from
  its 3 × 3 tile neighbourhood instead of one mosaic of the whole bounding box (the Park area is
  too large for memory), and only tiles within 150 m of a home are downloaded. A unit test
  shows the values equal the full-mosaic values.
- **Unchanged.** Everything else in revision 5 and amendment 1.
