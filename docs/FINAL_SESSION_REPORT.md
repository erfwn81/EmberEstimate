# Accelerated EmberEstimate session report

Continuation from the completed Phase 2 audit. The software lifecycle has been substantially
implemented and tested. **The research project is not complete:** eligible real classifier
training/test data, independent adjudication, source permissions and validated loss outcomes
remain unavailable. Gate D was used: synthetic software smoke tests only. No GitHub push.

## Phase audit

| Phase | Status | Evidence / tests | Scientific result | Blocker | Next action |
|---|---|---|---|---|---|
| 3A readiness/data | partial | Rights register, EXTERNAL_DATA_ACCESS.md, audit_readiness.py, exact-reason CSV and 146-case ledger; preregistration | Accepted QC 11 Eaton / 0 Palisades; zero real classifier-eligible rows; zero supported recoveries | xBD account/accepted release; LA identity/alignment/class support/rights | User obtains permitted external release; expert adjudicates LA data |
| 3B environment | complete | check_environment.py, pinned observed package list, CPU/GPU/AMP/loader/memory checks | Operational RTX 4070 runtime | No blocker observed; execution sandbox can deny GPU access | Preserve environment; do not change working drivers |
| 4 adapters/models/training | complete | Research package, YAML configs, generated xBD fixture, all encoders/modes, deterministic checkpoint round trip, leakage/external-protocol tests | Software behavior verified; no real xBD integration asserted | Real release/QC needed for scientific use | Import actual permitted release and review rows |
| 5 baselines | partial | Majority/random/difference and post/paired CNNs; two 3-epoch generated-data runs; 15-record inference checks | Zero real scientific experiments; five toy diagnostics only | No real multiclass/binary training corpus | Train only after an eligible gate passes |
| 6 paired/ablations | partial | ABLATION_STATUS.md; six mode/mask/context configurations; forward/backward tests | Paired benefit, LA subgroups and real CIs not yet measured | Same eligible event-disjoint data unavailable | Controlled one-factor comparisons under preregistration |
| 7 efficiency | partial | 32 synchronized RTX 4070 engineering cases, CSV, measured latency figure | Random-weight architecture runtime/memory measured | Accuracy-efficiency frontier/model selection lacks valid accuracy | Repeat with valid trained models under the declared selection rule |
| 8 uncertainty | partial | Temperature, reliability/ECE/Brier, entropy/review triggers and null-metric tests | No calibrated LA probability or validated OOD result | No independent real calibration/evaluation group | Obtain separate calibration group and evaluate untouched tests |
| 9 structural loss | partial | Loss module, bounds/aggregation tests, nine scenarios, method/assumption table | Hypothetical arithmetic only; no actual LA loss | Empirical ratios, verified costs/attributes/outcomes | Domain calibration and independent validation |
| 10 local application | complete | Eight Streamlit pages; all-page/empty-filter/private-QC tests; browser verification and synthetic screenshots | Review/demo software, no real predictive claim | Real prediction/cost inputs unavailable | Use synthetic mode; keep private QC on loopback |
| 11 paper/thesis/presentation | partial | Standalone paper and expanded report .tex; verified citations; 13-slide outline; diagrams/screenshots | Feasibility/software/engineering findings clearly separated from unmeasured science | Editor compiler bundle unavailable; scientific experiments incomplete | Compile when bundle is available; complete real evidence before submission |
| 12 cards/responsible use | complete | MODEL_CARD.md, DATA_CARD.md, RESPONSIBLE_USE.md | Scope/rights/limitations explicit | New evidence needed before any release claim | Update cards after independently validated results |
| 13 reproducibility/release | complete locally | 48 tests + 12 subtests; Ruff; v0.1 validation; release scan; reproducibility/checklist and local commits | Local software checks pass | Remote CI unrun; source/publication permissions unresolved | Review release checklist; push only with separate authorization |
| 14 future WRF-SFIRE | complete as design | WRF_SFIRE_FUTURE_INTEGRATION.md and primary coupled-model reference | No coupling/forecast/validation result claimed | Future authorization, exposure/vulnerability calibration and compute | Separate implementation phase; no other repository changed |

Exact commands and per-phase file evidence are in ACCELERATED_EXECUTION_STATUS.md and
REPRODUCIBILITY.md. “Complete” in a software/design row does not establish scientific validity.

## 1. Software complete

Preserved Phase 2 geospatial tools plus a new src/ember_estimate research package: crop
datasets, deterministic joint transforms, xBD-format and Phase 2 view adapters, optional
mask/context/missingness/structure inputs, leakage validation, weighting/sampling/focal loss,
four image modes, three compact torchvision encoder families and a tiny test encoder.
Training includes seeded AdamW/cosine/AMP/early stopping, validation macro-F1/NLL selection,
atomic trusted checkpoints, provenance and inference. External evaluation checks unchanged
protocol/development hashes, taxonomy, event/spatial groups and decoded-image duplication.
Production checkpoint-resumption validation remains future work; best-checkpoint inference
and repeatable fresh runs are tested.

Metrics retain unsupported/undefined results rather than silently zero-filling. Calibration
requires a separate declared split; no test-event temperature fitting. Human-review records
carry probabilities, confidence status, entropy, flags/reasons and model/dataset versions.
No supported OOD detector or scientifically valid LA predictions exist.

## 2. Data complete and exact eligibility

The immutable real QC snapshot remains:

| Event | Total | Accepted QC | Review | Rejected | Real classifier training |
|---|---:|---:|---:|---:|---:|
| Eaton | 50 | 11 | 39 | 0 | 0 |
| Palisades | 107 | 0 | 107 | 0 | 0 |
| Total | 157 | 11 | 146 | 0 | 0 |

Class counts remain 86 no damage / 7 affected / 2 minor / 0 major / 62 destroyed. Types:
33 single-story SFR / 77 multistory SFR / 40 utility-miscellaneous / 7 school. All accepted
records are Eaton residential/destroyed. No thresholds or official labels were changed.
No review case was promoted or declared irrecoverable solely from a flag. No new candidate
dataset version was created. The 146-case ledger retains original status/reasons, evidence,
recovery method, new status, reviewer requirements and source hashes. Exact reasons overlap.

Frozen manifest checksum, revalidated after implementation:
`bed11b1c7988096a565445e9626c266199a5490ddffacb425f37b1cd6bc33e4d`.

Real train/validation/calibration/final-test event assignments: **none**. Actual scientific
training and test sample counts: **zero**. Synthetic-smoke-v1 has 40 unique train, 15 validation
and 15 test rows, with fictional smoke_train/smoke_validation/smoke_test events and no calibration
split. The same 40 generated train rows are reused by software baselines and engineering
epochs; they are not additional real samples. Temporary unit-test fixtures are not research
datasets. The app's separate 20 examples (ten per displayed event name) are fictional.

## 3. Scientifically valid observations

The narrow Phase 2 source-linkage/QC findings and explicitly limited held-out relative
registration diagnostics remain observed evidence. Regional RMS: Eaton 2.748→0.524 m;
Palisades 1.082→0.422 m. Local support is 48/50 and 6/107. Spatial dependence, absolute
accuracy, source/season confounding and lack of independent expert truth remain limitations.
The new architecture costs are valid engineering observations for this measured environment,
not evidence of wildfire classifier skill. No scientific baseline or ablation experiment ran.
reports/experiments/baseline_results.csv contains its schema/header and zero result rows.

## 4. Smoke tests and exact toy diagnostics

Tiny paired and post-only models each ran three epochs on generated shapes, with seed 17,
64 px, batch 5, AdamW learning rate 0.001 and CUDA FP16 mixed precision. The original runs
took 0.692 s paired and 0.503 s post-only; best epoch 3 by the declared validation selection.
Both have best.pt and run.json under ignored outputs/training/. Inference uses 15 generated
test records. These are execution checks, not successful damage-classification experiments.

| Software-only baseline | Toy macro F1 | Toy balanced accuracy | Toy Brier | Toy ECE |
|---|---:|---:|---:|---:|
| Majority | 0.066667 | 0.200000 | 1.600000 | 0.800000 |
| Stratified random, seed 17 | 0.213333 | 0.200000 | 1.600000 | 0.800000 |
| Simple difference/logistic | 1.000000 | 1.000000 | 0.521572 | 0.614090 |
| Tiny paired | 0.066667 | 0.200000 | 0.796604 | 0.016815 |
| Tiny post-only | 0.066667 | 0.200000 | 0.796993 | 0.033530 |

The perfect difference result reflects intentionally colored toy shapes and conveys no fire
understanding. Low ECE on this tiny artificial test is not calibrated real confidence. Paired
toy accuracy is 0.2, severe-shape recall 0.0 and FNR 1.0; none is an LA result. Full per-class
metrics, ranking metrics, confusion/reliability outputs and synthetic error gallery remain
local under outputs/evaluation/ and reports/. No class merge was chosen to improve scores.

## 5. Engineering results and publishable candidates

32 cases cover four variants × 64/224 px × batch 1/8 × FP32/FP16, with five warmups and 20
synchronized repetitions. Original classifier stacks are replaced with dropout/linear task
heads; these are feature-encoder variants, not stock ImageNet classifiers. Random weights
are used for timing. No pretrained weights were downloaded.

| Variant, 224 px/batch 1/FP32 | Parameters | Median model ms | p10–p90 ms | Cached end-to-end ms | Peak allocated bytes |
|---|---:|---:|---|---:|---:|
| ResNet-18 post | 11,179,077 | 0.740731 | 0.735809–0.905308 | 2.099232 | 76,660,224 |
| EfficientNet-B0 post | 4,013,953 | 1.745512 | 1.722459–1.783379 | 3.210908 | 46,594,048 |
| MobileNetV3-small post | 929,893 | 1.110596 | 1.104004–1.159876 | 2.567245 | 25,690,624 |
| ResNet-18 paired | 11,184,197 | 1.452914 | 1.448326–1.610607 | 2.841305 | 76,682,752 |

Full exact throughput, precision/resolution effects, reserved memory, state bytes, CPU RSS
and synthetic epoch times are in reports/efficiency/benchmark.csv and EFFICIENCY_REPORT.md.
The desktop GPU is not exclusive; warm-cache loading is not a cold-storage benchmark.
No energy/carbon estimate is measured. Accuracy-efficiency figures say “not yet measured”
and contain no invented accuracy frontier. No scientific model is selected.

Potentially shareable material, after owner/institutional/source-term review: source-free
software, aggregate QC findings, appropriately described engineering timings, generated
diagrams and explicitly fictional screenshots. This report is not legal permission or a
submission-ready validated classifier/loss paper. A project code license still needs the
owner's decision before a formal software release.

## 6. Local-only artifacts

Real source records/pixels, private QC crops/galleries, source IDs/coordinates, derived joined
tables, all checkpoints and generated reports remain ignored. Default application screenshots
are generated-data demonstrations; real private-QC screenshots must not be published without
permission. The application binds loopback and keeps official label display disabled by
default. No real model prediction, calibrated confidence or actual loss is shown for LA rows.

## 7. Unresolved permissions and data access

DINS derivative/training/publication uses and weights remain unresolved. Maxar is noncommercial;
weight distribution is unresolved. Third-party NASA radar downstream terms remain unresolved.
NOAA/NAIP source permissiveness does not clear joined labels. ORNL attribution remains required.
County members-only records are excluded; assessor selected-use rights remain unresolved.
NSI release/value vintage distinctions are documented, but no actual LA costs were acquired.

The official xBD rendered page states CC BY-NC-SA 4.0. Its signup requires user registration
and Rules/Terms acceptance; neither was performed. Actual release sizes, wildfire-only download
availability and alignment still require authenticated inspection. BRIGHT's inspected train/val
archive is 10.2 GB; no archive was downloaded. USGS/Marshall resources are not silently treated
as ready aligned RGB building-classification corpora. See DATA_LICENSES.md for primary URLs.
The conservative package-transfer estimate is below 7 GB including resolution/installation
passes; no full imagery mosaic, >10 GB download, pretrained weights or system-driver change.

## 8. Professor/expert input

Independently adjudicate local control points, missing/shared/accessory building identity and
visible-image versus inspection-category meaning. Review DINS/xBD harmonization, scientific
class support and sample-size goals, severe-recall constraints, event/calibration protocol,
regional replacement-cost concept/vintage and empirical damage ratios. Agree on defensible
claims, authorship, institutional publication review and privacy/source obligations.

## 9. User action

Register/sign in to the official xBD portal personally, review/accept applicable terms, obtain
the current download manifest/byte sizes and place only authorized files under ignored data/.
Do not paste credentials into the repository or chat. Obtain approval before transfers >10 GB.
Arrange the expert review and intended-use permission confirmations above. A GitHub push
still needs separate authorization. To use the software now, run the synthetic local app.

## 10. What a defensible paper still needs

Real permitted training/development data, expert-reviewed LA identity/registration/classes,
an untouched event-disjoint final evaluation, valid uncertainty/calibration, fair paired and
efficiency ablations with adequate independent groups, and legitimate cost/ratio/outcome
validation. Source-defined classes and all exclusions must remain visible. The current paper
and expanded thesis report clearly mark missing scientific results. Compilation was attempted
for both standalone sources, but the built-in compiler could not retrieve its uncached
Tectonic bundle. No PDF compilation/layout success is claimed; sources remain saved and
editor-opening requests were issued.

## Tests, Git and local delivery

48 pytest tests plus 12 subtests pass. Ruff and git diff --check pass. Frozen validation finds
zero structural errors, 157 records and 146 quality-flagged records. The release scanner finds
no flagged publication-candidate artifacts or common credential signatures; manual review is
still required. Two non-failing dependency deprecation warnings remain (Affine multiplication
and Streamlit's pandas reset_index). Type checks are not configured. New CPU research CI is
configured but not run remotely. Prior Phase 1 CI does not certify this continuation.

Local commits from this continuation:

1. a0c77f3 — readiness/rights audit and preregistered fallback.
2. 3becd1e — adapters/model infrastructure and verified GPU environment.
3. 799dd9d — engineering efficiency and explicit synthetic experiment evidence.
4. a084853 — application and illustrative structural-loss module.
5. Final documentation/release-audit commit contains this report and final UI/readability
   refinements; use git log -5 --oneline for its content-addressed identity.

Started on main at e044b1a, two commits ahead of origin/main. Work is saved in coherent local
commits; nothing has been pushed. The final handoff reports the verified clean/ahead state.
No WRF-SFIRE code/repository was modified. Ignored material remains under data/, outputs/,
reports/ and .venv/; no user files were deleted. Generated figures/screenshots are not staged.

Run now:

```bash
cd /home/erfan/Documents/Projects/EmberEstimate
.venv/bin/python -m streamlit run app.py
```

Open http://127.0.0.1:8501. The app was started and browser-verified in this session. For tests:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python scripts/validate_phase2.py data/processed/emberestimate-pilot-v0.1
```

Synthetic screenshots: outputs/screenshots/overview.jpg and building-inspection.jpg.
Thirteen-slide outline: PRESENTATION_OUTLINE.md. Exact installation, data-action, training,
evaluation, benchmarking, loss and app commands: REPRODUCIBILITY.md.
