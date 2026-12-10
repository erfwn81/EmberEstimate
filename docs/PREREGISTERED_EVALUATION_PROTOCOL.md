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

# Revision 4 — multi-fire active-fire forecasting (registered 2026-12-10)

Registered after the fire list and inputs were chosen and **before** any revision 4 feature
table was built or any model was fitted. Revision 3 and its Eaton test are complete and are
not rescored or changed; this revision adds fires and features. Decisions D037–D039.

- **Question.** At an issue time *t*, does a model trained on many California fires rank the
  residential buildings not yet reached by the fire better than (a) the distance to the known
  fire and (b) the revision 3 model trained on Palisades alone?
- **Fires.** The `REGISTRY` in `src/emberestimate/active_fire/fires.py`: 20 Southern
  California (and Kern County) fires from 2018-11 to 2025-01 with ≥ 20 destroyed DINS
  structures; a fire is kept if it has ≥ 20 destroyed and ≥ 20 not-destroyed residential
  records. **Test fire: Mountain (Ventura County, 2024-11-06)**, chosen before any feature was
  built because it is the largest wind-driven Santa Ana fire not yet used; it is built but
  never inspected, and scored **once** with a lock (as Eaton in revision 3). Every other fire
  is development data, including Eaton, whose revision 3 test is complete. Eaton numbers in
  revision 4 are therefore not blind.
- **Populations.** Primary: the regional population of revision 3 amendment 1 (DINS
  residential records plus uninspected residential USA Structures footprints ≥ 60 m², > 15 m
  from any DINS point, in the DINS extent + 600 m, labelled not destroyed). Revision 3 showed
  that the DINS-only population is conditioned on the eventual burn area (distance ranks
  below chance there), so the regional population is the practical forecasting question.
  Secondary: the inspected (DINS-only) population. Labels as in revision 3.
- **Information rule.** As revision 3, generalised: GOES-16 FDC before 2019-02-12, GOES-17
  until 2023-01-04, GOES-18 after; VIIRS I-band where the NOAA archive exists (2024-02 on);
  HRRR runs initialised at even UTC hours ≤ *t* − 2 h (leads 3/5/7 h; even hours for every
  fire, Palisades and Eaton included, to keep downloads under the 10 GB rule). Discovery time
  and origin from WFIGS Incident Locations. LANDFIRE FBFM40 from the last release mapping
  fuels before the fire (LF2016 for 2018–2022, LF2023 for 2023, LF2024 for 2024–2025).
- **Features.** Revision 3 static and dynamic features, with building densities counted over
  every footprint centroid plus every DINS point without a footprint within 20 m. Revision 4
  set `V4`: static = nearest-building distance, building counts (30/100/300 m), slope, 100 m
  slope, 300 m TPI, distance to wildland fuel, wildland fuel shares (absolute elevation,
  aspect and footprint area are dropped as not portable across fires: footprint layers drawn
  after older fires miss destroyed homes); dynamic = the revision 3 dynamic features plus
  downwind and crosswind distance from the nearest recent detection (km, wind at that
  detection), wind push (front wind speed × downwind cosine), log known fire area (GOES
  pixels), log 3-hour area growth ratio, log fire radiative power within 5 km per GOES scan in
  the last 2 h, share of structures within 300 m already inside the known fire area, and the
  terrain slope from the nearest recent detection to the building.
- **Models (fixed, no tuning).** `distance` (unfitted, −distance to the known fire area);
  `R3_palisades` (revision 3 SD gradient boosting fitted on Palisades only); `R3_pooled`
  (revision 3 SD features, gradient boosting, pooled fires); `V4_logistic`, `V4_hgb`
  (revision 3 hyperparameters; monotone: decreasing in log distance and log recent distance,
  increasing in log ember exposure and the reached share) and `V4_ensemble` (mean of the two
  probabilities). Pooled fits weight each row by 1/√(at-risk rows of its fire) and use at most
  100,000 at-risk rows per fire (random, seed 0); evaluation uses every row.
- **Development evaluation.** Leave-one-fire-out over development fires: each fire is scored
  by models fitted on the other development fires (`R3_palisades` on Palisades uses the
  revision 3 block out-of-fold scores). Per fire: mean ROC-AUC over eligible issue times
  (≥ 10 destroyed and ≥ 10 not destroyed in the at-risk set). Summary: mean over fires with at
  least one eligible issue, with 500 resamples of 937.5 m blocks stratified by fire.
  **Selection rule:** the `V4_*` model with the highest summary AUC in the primary population
  becomes the final model. Also reported: Palisades within-fire block cross-validation with
  the other fires added to every training fold.
- **Primary test (Mountain, once).** Final model refitted on all development fires. Mean
  ROC-AUC over Mountain's eligible issue times, final model minus `distance`, regional
  population, 95% interval from 1,000 block resamples; supported if the interval is above 0.
  Secondary: final minus `R3_palisades`; the inspected population; Recall@10%; Brier and
  calibration slope. Every number is reported, including a null or negative result.

# Revision 7 — class-balanced pooled training, tested on a Northern California fire (registered 2026-12-10)

**Numbering.** The main branch carries a separate revision 4 and a revision 5 (Park Fire).
This branch's revision 4 (Mountain test) is to be renumbered 6 when the two lines are
reconciled, so this round is revision 7 on both. Revision 4 and its Mountain test are complete
and are not rescored or changed.

Registered after four exploratory pilots on the development fires (D046) and **before** any
Camp Fire input was downloaded. What was seen of Camp beforehand: its DINS incident number and
damage-class counts for all structure types (the eligibility check), and its WFIGS discovery
time and origin. No Camp feature, detection, weather field or building table exists yet.

- **Question.** At an issue time *t*, does the revision 7 model rank the residential buildings
  not yet reached by the fire better than the revision 4 final model on a new fire from a
  region the models have never seen?
- **Fires.** Development: the revision 4 development fires with at-risk rows (Woolsey, Tick,
  Valley, Bobcat, Fairview, Borel, Bridge, Airport, Palisades, Eaton) plus Mountain, whose
  revision 4 test is complete: 11 fires. **Test fire: Camp (Butte County, discovered
  2018-11-08 14:29 UTC, DINS `CABTU 016737`)**, chosen because it is the most destructive
  California fire with a GOES-16 fire-detection record and it lies in a region absent from the
  development set (Sierra Nevada foothills, conifer fuels, Northern California). It is built
  with the same pipeline (GOES-16 FDC, HRRR, LANDFIRE LF2016, USGS 3DEP, USA Structures, DINS),
  never inspected, and scored **once** with a lock. GOES files already downloaded for Woolsey
  (same days) are hard-linked rather than fetched again. Known limitation: the pipeline works
  in UTM zone 11 and Camp lies in zone 10 (0.15% scale error, about 3° grid convergence;
  winds are rotated to true north before use).
- **Populations, labels, information rule.** As revision 4 (regional primary, inspected
  secondary).
- **Revision 7 model (fixed, no selection step).** `V7_ensemble` = mean of the probabilities of
  `V7_logistic` (revision 4 logistic on the `V4` features) and `V7_hgb` (revision 4 boosted
  trees on `V4` plus within-issue percentile ranks of 11 features: log distance to the known
  and the recent fire, log ember exposure, reached share, wind push, downwind distance, gust,
  log FRP nearby, approach speed, 100 m building count, wildland distance; monotone as revision 4
  plus increasing in the ranks of distance (closer = higher rank), recent distance, ember
  exposure and reached share). Training weights: inside each fire, destroyed and not-destroyed
  rows carry equal weight; every fire carries the same total weight. Every destroyed row of a
  fire is used (at most 50,000) and not-destroyed rows fill the sample to at most 100,000 per
  fire (seed 0). Code: `src/emberestimate/active_fire/v7.py` (`MEMBERS`, `SCHEME`, `FINAL`).
- **Comparators.** `V4_ensemble` (revision 4 final model and weights) refitted on the same 11
  fires; `R3_palisades`; `distance`.
- **Development evaluation (not blind).** Leave-one-fire-out over the 11 development fires, as
  revision 4, both populations, 500 fire-stratified block resamples
  (`scripts/active_fire/v7_models.py`). The pilots that chose the model used these same fires,
  so these numbers are optimistic; only the Camp test is an unbiased estimate.
- **Primary test (Camp, once).** Both models refitted on all 11 development fires. Mean
  ROC-AUC over Camp's eligible issue times (≥ 10 destroyed and ≥ 10 not destroyed at risk),
  `V7_ensemble` minus `V4_ensemble`, regional population, 95% interval from 1,000 resamples of
  937.5 m blocks; **supported if the interval is above 0**
  (`scripts/active_fire/camp_test.py`).
- **Secondary.** `V7_ensemble` minus `distance` (regional); the inspected population; Recall@10%;
  destruction-weighted AUC (per-issue AUCs weighted by the destroyed homes still ahead);
  AUC over the first 12 issue times; the Compare page's arrival scorecard (each home judged on
  its last forecast before the detected fire reached it, warning list = top 25%); Brier score
  and calibration slope (the class-balanced model is not calibrated to the base rate; reported
  as is). Every number is reported, including a null or negative result.
- **Web app (fixed now).** Camp is added; every fire shows both models (scores from this
  revision: leave-one-fire-out on development fires, the single test on Camp). If the primary
  test is supported, `V7_ensemble` becomes the default "new model" and `V4_ensemble` is offered
  as last round's model; otherwise `V4_ensemble` stays the default and `V7_ensemble` is offered
  beside it. The rule that Palisades opens on the model trained on Palisades (D045) stays.

## Revision 7, amendment 1 (2026-12-10, after the Camp build audit, before any Camp score)

The Camp build audit, which has no outcome counts, showed that only 1,005 of the 7,304 GOES-16
detections in the Camp box (all within 30 km of the origin) were attributed to the fire, so
the detected fire reached only 260 of 25,328 homes in 36 hours, although Paradise burned on
the first day. Cause: at Camp, GOES-16 views the fire at a slant and neighbouring pixels are
3.9 km apart east to west, more than the 3.5 km link radius of the attribution, which was set
on 2.3–2.9 km pixels. The detected fire could only grow north–south from its first pixel.

- **Change.** A detection also joins the fire when its pixel shares an edge with the pixel of a
  detection already attributed and available no later than itself (corner contact is not
  enough). The rule was fixed on this geometry before its effect was computed, and it is
  applied to every fire (`dataset.attribute_detections`, D047).
- **Effect.** Camp: 7,304 of 7,304 detections attributed. Woolsey (the other 2018 GOES-16
  fire): 6,244 instead of 6,234; the 10 added are later scans of pixels already in the fire,
  which now join a few minutes earlier; the Hill Fire's detections stay excluded. Every other
  fire: identical.
- **Consequences.** Woolsey and Camp are rebuilt, and the development evaluation is rerun on
  the rebuilt Woolsey so that the development numbers describe the models used for the test.
  The model, weights, comparators, fires, metrics and decision rule are unchanged. Revision 4,
  its Mountain test and the revision 3 Palisades and Eaton results are unaffected (Mountain,
  Palisades and Eaton are identical) and are not rescored. The revision 7 pilots used the
  earlier Woolsey build and are not rerun.
