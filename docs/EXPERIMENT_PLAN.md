# Research and experiment plan

Status: planned; no trained models, scientific metrics or estimated dollar losses exist.
Phase 0/1 is the only currently authorized implementation. This plan preserves the full project
design for later continuation without implying those phases are complete.

## Questions and gates

Test whether compact paired imagery improves damage discrimination over post-only imagery,
whether NASA context adds value beyond image/structure-type features, and which configuration
offers the best severe-damage recall, calibration and efficiency on the actual RTX 4070.

Before Phase 2: demonstrate at least 20 visually inspected pre-image → post-image → footprint
→ inspection-label → structure-type chains in an identified event. Freeze sources, acquisition
dates, permitted uses and QC provenance. A successful catalog query alone cannot pass this gate.
Before Phase 3: verify registration/masks, crosswalk and supervised eligibility, label/footprint
uniqueness, event split integrity, source licensing and usable hardware environment.

## Splitting and model selection

Never randomly split neighboring structures from the same fire between training and testing.
With only two events, a three-way event-disjoint train/validation/test split is impossible.
Do not silently use buildings within the training fire as an independent validation event.

Prefer a third independently sourced wildfire event for validation, then hold a whole LA event
for test. External xBD wildfire imagery may support pretraining or separate domain evaluation
after terms/definitions review. If only two events remain, pre-register a fixed training and
selection procedure using external development data, test one held-out event once, and report
both directional transfers as exploratory. Test labels cannot tune architecture, thresholds,
calibration or cost ratios. Describe the domain differences and weak generalization evidence.

## Controlled sequence

| ID | Planned comparison | Fixed controls |
|---|---|---|
| B00 | Majority-class predictor | Majority from training labels only |
| B01 | Post-only compact classifier | Same buildings/split/augmentation as paired comparison |
| B02 | Pixel/feature difference | Registration and image normalization fixed |
| B03 | Random forest or gradient boosting | Feature recipe fixed; no post-label-derived NASA target leakage |
| B04 | Siamese ResNet-18 | Shared backbone, compact fusion; no large transformer |
| A01–A09 | Weighting, focal loss, sampling, masks, context, registration, augmentation, NASA, calibration | One major change per experiment; compare to fixed B04 or declared predecessor |
| E01–E03 | ResNet-18, EfficientNet-B0, MobileNetV3 | Same input size, hardware, crop cohort and measurement protocol |
| E04+ | Mixed precision, smaller images, supported quantization/pruning | Report severe-recall changes; distillation only with useful teacher |

Use configurable image size and batch size, gradient accumulation, deterministic evaluation,
seeded data workers, efficient loading and checkpoint/resume. Mixed precision applies only on a
verified compatible device. CPU fallback supports basic tests, not an invented GPU benchmark.

## Metrics and uncertainty

Report macro F1, balanced accuracy, per-class precision/recall/support, confusion matrices,
major-or-destroyed recall, severe false-negative rate, multiclass Brier score and defined-bin ECE.
Document missing-class handling. Review thresholds and calibration fit use development data
only. Report by fire and structure type. Cluster/bootstrap by appropriate geographic units and
acknowledge that two events cannot estimate robust across-event uncertainty.

For each serious model record parameters, serialized file bytes, total training time, inference
latency per building and throughput, peak GPU allocated/reserved memory and process peak RSS.
Record CPU/GPU/driver/CUDA/PyTorch versions, precision, batch/image size, warmup, repetitions,
device synchronization, transfer/preprocessing inclusion and test cohort. Batch throughput is
not single-building latency. Measure training and inference separately. Energy is unavailable
unless a documented, reliable telemetry/integration method is used; do not infer it from TDP.
Plot Pareto fronts against parameters, latency, GPU memory and file size, retaining severe recall.

## Experiment ledger contract

`experiment_id, git_commit, dataset_version, crosswalk_version, source_versions, seed,
config_path, hardware, environment_lock, train_seconds, validation_metrics, test_metrics,
peak_gpu_bytes, peak_cpu_bytes, checkpoint_path, checkpoint_hash, notes`.

No completed experiment rows yet. Never fill planned measurements with plausible numbers.
Dataset/checkpoint paths are local or approved external storage, not committed binaries.

## Structural loss and later deliverables

Use replacement cost × Σ(class probability × assumed/calibrated class damage ratio). Record
cost source, year, currency, occupancy and floor-area basis. Footprint area is not total floor
area; assessed improvement value is not a replacement estimate. NSI modeled values need release,
depreciation and price-year review. Do not infer a damage-to-dollar ratio from DINS category
percentages without justification. Use explicit sensitivity scenarios until accepted vulnerability
or repair evidence supports calibration; propagate correlated classification/cost/ratio uncertainty.

Later application: map, footprint, source-aware structure type, pre/post/mask, probabilities,
review flags, cost provenance, loss ranges and event/type aggregation, with a prominent warning.
Paper/thesis: verified sources, methods, measured tables, ablations, efficiency plots, failure
gallery and reproducibility checklist. Presentations summarize only observed results. Future
WRF-SFIRE design must separate post-event assessment from scenario prediction; no integration now.

## Phase 2 evidence update

No experiment/model-training row exists. The local 157-record QC snapshot has 11 accepted
Eaton/destroyed examples and no accepted Palisades examples. Most local alignments and several
associations need review. PHASE2_EVALUATION_PLAN.md supersedes preliminary dataset-readiness
assumptions: preserve five-class labels, obtain reliable negatives/minor/major coverage, address
event/source confounding and verify external wildfire development events before training.
