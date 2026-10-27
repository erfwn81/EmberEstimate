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
