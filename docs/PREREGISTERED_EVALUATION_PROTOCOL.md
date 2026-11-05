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
