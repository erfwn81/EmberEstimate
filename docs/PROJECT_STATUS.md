# Project status

Updated: 2026-12-10 (America/Los_Angeles).

## Active-fire forecasting — revision 7 complete (2026-12-10)

Protocol revision 7 (D046): a class-balanced, equal-fire-weight average of a logistic model and
boosted trees with within-hour rank features (`V7_ensemble`), chosen after four pilots on the
11 development fires. Amendment 1 (D047) fixed the detection attribution after the Camp build
audit; Woolsey and Camp were rebuilt. Development (D048, not blind): 0.855 against 0.832 for
revision 4's model refitted the same way. **Camp test (D049): 0.828 against 0.817, difference
+0.011 (−0.011 to +0.035); not supported.** The app keeps revision 4's model as the default and
offers the new one beside it. Exploratory: in Camp's first two hours both models were at chance
(0.50 and 0.54) against 0.76 for distance; the registered mean over hours hid it.

Pilots for a next round (D050, exploratory, 12 development fires with Camp): reweighting
towards large fires or the hours when homes are lost, dropping the static inputs, and blending
with distance or a wind-stretched distance found no robust gain over revision 7 on the
destruction-weighted AUC (best blend 0.803 against 0.799, within fit-to-fit jitter), so no
revision 8 was registered and no test fire was spent. The next step needs new information:
more large urban fires (Tubbs 2017 has GOES-16 detections; the 10 GB download rule needs the
user's approval to go further) or better spread physics.
Reconciliation with main (its revisions 4 and 5) is still pending the user's decision.

## Active-fire forecasting — revision 4 complete (2026-12-10)

Protocol revision 4 added fires from the same public sources. Of the 20 registry fires, 7 fail
the residential size rule and 2 have no at-risk homes at the first forecast, which leaves ten
development fires; Mountain was tested once. The final model was selected on the development
fires: the average of logistic and boosted trees on the new features, leave-one-fire-out mean
0.827 against 0.729 for distance and 0.712 for the Palisades-only model.

- **Mountain, primary (all homes in the area).** 0.950 against 0.705 for distance: +0.244,
  interval +0.137 to +0.399. **Supported.**
- **Mountain, secondary.** Against the Palisades-only model, +0.088 (+0.044 to +0.151).
  Inspected homes: no model beats distance.
- **Palisades.** The new model, which never saw Palisades, ranks its early hours near chance.
  The web app therefore opens Palisades on the earlier model and offers both models
  everywhere (D045).

The Compare page shows each home's last forecast before the fire reached it. Details:
ACTIVE_FIRE_RESULTS.md and D040–D045.

## Active-fire forecasting — Stages 1–5 complete (2026-11-30)

Palisades was used for development and Eaton was tested once, under protocol revision 3 and
amendment 1. Primary result: among inspected buildings not yet reached, fire and wind
information did not improve the ranking of eventual destruction on Eaton (SD − S +0.011,
interval −0.033 to +0.033), so the hypothesis is not supported. Regional secondary result:
fire information ranks buildings (boosted SD 0.718, distance 0.657) while static models
reverse. Details: ACTIVE_FIRE_RESULTS.md and D034–D036. The local-only forecast replay page
is enabled with `EMBER_FORECAST=1`. Data, predictions and models stay git-ignored.

### Starting note (planning, earlier the same day)

Branch `codex/active-fire-forecasting-app`, based on `phase3-palisades-dataset` (`2afaeb9`).
Following the advisor's question (which houses are at risk while a fire is burning), the
reading collection, roadmap and 20-page study guide from `codex/research-reading-guide-2026-11-29`
were brought in file by file (that branch is based on old `origin/main`; never merge it).
ACTIVE_FIRE_REVIEW.md records what the five core papers and six linked repositories offer
and what must not be copied (random splits, post-fire features, reconstructed intensity).
ACTIVE_FIRE_START.md records the verified starting state, the research question (eventual
destruction given information known at *t*, scored on buildings not yet reached), fire-role
options and a five-stage gated plan. Next step: Stage 1, the static Palisades baseline from the
public Farajpoor feature table. Open decision for the user: which fire is the final test.
No experiment, download or push has occurred. See D027–D033.

## Authorized scope

The accelerated continuation brief now authorizes remaining software/research phases under
explicit data gates. Gate D permits synthetic software smoke training; real classifier training
remains ineligible on the current 11 destroyed-only accepted examples. No push, no >10 GB
unapproved transfer, no system driver changes, and no separate WRF-SFIRE modification.
See ACCELERATED_EXECUTION_STATUS.md and PREREGISTERED_EVALUATION_PROTOCOL.md.

## Phase 2 — feasibility/QC deliverables complete; training readiness remains open

Objective: build a trustworthy versioned Eaton/Palisades pilot with measured registration,
explicit associations/exclusions, actual multi-source imagery comparisons, NASA context and
validated metadata. A local `emberestimate-pilot-v0.1` QC snapshot now exists, with review cases
retained. It is not a final trusted training dataset or permission-cleared public release.
No Palisades record yet passes all local QC requirements. The Phase 2 completion-gate audit
is in PHASE2_DELIVERY_REPORT.md: the requested feasibility checks, retained uncertainty,
source comparisons, rights register, validated version and tests are delivered. Completion
does not establish training or publication eligibility. Earlier status wording incorrectly
treated training-data readiness as an additional Phase 2 completion requirement; see D018.

Expected changes: new src modules for association, registration, raster crops, metadata/schema
validation, provenance, deterministic manifests and auxiliary features; Phase 2 acquisition/build
commands; synthetic and integration tests; source/config/environment files; README and all
source/license/crosswalk/review/status/decision documentation. Local source observations and
derived imagery remain in ignored data/ and outputs/. No source dataset or model weights in Git.

Risks: live service failures; acquisition-date, sensor-GSD and output-posting differences;
unresolved DINS/derived-output rights; Maxar noncommercial terms; uncertain local registration;
stale/merged/missing footprints and narrow class/type coverage. Keep cumulative planned
downloads below 10 GB; ask before a larger single/grouped transfer. CPU preprocessing can
continue on CPU. The host driver is healthy; the old NVML error was sandbox access, not a
diagnosed driver fault. See the verified delivery evidence below.

## Phase 0

Initial folder was empty apart from protected environment placeholders. GitHub remote was
reachable with network permission and contained no refs. Initialized main without replacing
existing project work. Added src package, CLI, tests, CI, ignore rules, documentation and pilot
constraints. No optional ML/geospatial dependencies installed.

Hardware: Linux x86_64, Python 3.14.4, 171 GiB reported free; PCI identifies GeForce RTX 4070.
NVIDIA driver communication fails, so CUDA and VRAM are unverified. CPU tools are usable.

Validation: all 7 initial standard-library tests passed. Phase 0 is complete. Phase 1 may
proceed without GPU. CI additionally specifies pytest/Ruff on Python 3.11, 3.12 and 3.14;
remote CI is not yet verified.

## Phase 1 — local feasibility milestone complete

Verified official source metadata and prepared source/license inventory, source-aware crosswalk,
data dictionary, experiment plan, model-card status, review protocol and feasibility report.
Small public address-free Eaton queries yielded 50 DINS inspections and 53 ORNL/FEMA footprints,
38 unique spatial candidates and 12 unmatched points. Maxar Jan 1/Jan 10, 2025 COG windows
supplied real paired imagery. Codex visually inspected 28 pairs and accepted 20 for local
identity/visibility feasibility; eight need expert review. See PILOT_VISUAL_REVIEW.md.

Accepted examples are all residential/destroyed; five-class separability and other structure
types remain unverified. This is not expert engineering review or independent damage validation.
Original imagery, coordinates and source record IDs are local/ignored; metadata hashes and
public source URLs are recorded in SOURCE_SNAPSHOTS.json. Gallery manifests preserve acquisition
state; the versioned review log records subsequent decisions.

Validation: editable installation works; 14 pytest tests (plus two subtests) pass with pilot
dependencies; Ruff passes. Environment snapshot is requirements/phase1-python314.txt. CI is
configured and verified: all four jobs passed in
[GitHub run 40441953976](https://github.com/erfwn81/EmberEstimate/actions/runs/40441953976)
for code commit `ece9ec2` (Python 3.11/3.12/3.14 smoke/style and Python 3.12 pilot matching).

## Local continuation artifacts

- `data/metadata/`: source/license metadata, event aggregates, successful and invalid query evidence.
- `data/pilot_metadata/`: hash-verified address-free pilot snapshots and STAC items.
- `outputs/pilot/`: first 20 paired PNGs, manifest.json, qc.json, five contact sheets.
- `outputs/pilot_more/`: next eight paired PNGs, manifest.json, qc.json, two contact sheets.
- `.venv/`: editable package plus dev/pilot extras; no PyTorch/training stack installed.

Reproduce in a fresh output folder with the commands in PILOT_REVIEW.md. A continuation on
another machine must reacquire these ignored files; Git contains the code, source URLs, hashes
and review documentation, not the source dataset.

## Outstanding constraints

DINS/derived-output permissions remain unresolved; Maxar is noncommercial. No dataset, photos
or weights may be published on the strength of public access alone. Phase 1 registration,
NOAA/NASA and GPU findings are superseded by the Phase 2 evidence below. Remaining local
alignments, missing/shared footprints, visible-label review and narrow class/type coverage
prevent a training-ready dataset. xBD release terms, NSI cost vintage and assessor terms remain
future-stage items. No operational claims are supported.

Git delivery: Phase 0 commit `59fa684` and Phase 1 code commit `ece9ec2` pushed successfully
to origin/main. A final documentation-only handoff commit records this verified result; its
message skips redundant CI. User authorized pushing. No datasets or imagery were published.

## Continuation contract

Read this file and inspect Git status at the start of every phase. State objective, expected
files, data/license/storage risks. At phase end, test, update this file and decisions, record
blockers, commit coherent work and give the next command. Keep unsuccessful access attempts
visible. Never silently pass a data-access or licensing blocker.

Current continuation: audit real-data eligibility, build/test model infrastructure using the
authorized synthetic fallback, and continue independent loss/application/documentation work.
Real training still requires accepted multiclass/binary examples and source rights. The user
has authorized this readiness work; no repeated phase permission request is needed. No push.

Exact immediate command:
`.venv/bin/python scripts/validate_phase2.py data/processed/emberestimate-pilot-v0.1`

## Phase 2 delivery evidence

Implemented association/geometry rules, source-aware schema, common-grid crops and masks,
stable-reference registration and synthetic tests, actual NOAA/NAIP/Maxar comparisons, NASA
radar features, deterministic manifests, integrity validation and source/rights/evaluation reports.

QC snapshot: 157 records (50 Eaton, 107 Palisades), 11 accepted Eaton, 39 review Eaton,
107 review Palisades, zero permanently rejected. All records and reasons remain. Pilot classes:
no damage 86, affected 7, minor 2, major 0, destroyed 62, unknown 0. Types: 33 single-story SFR,
77 multistory SFR, 40 utility/accessory and 7 school records. The selected sample is not regional
prevalence; five-class training is infeasible on it.

Regional held-out RMS: Eaton 2.748 → 0.524 m (9.005 → 1.717 px; review), Palisades
1.082 → 0.422 m (1.804 → 0.703 px; accept). Building-local residuals exist for 48/50 Eaton and
6/107 Palisades records. Nineteen of the original 20 accepted Eaton feasibility examples have
local measurements; example 22 remains unmeasurable. Do not propagate regional success to
unmeasured buildings. Full measured/type/class tables: PHASE2_COUNTS.md.

Pixels ingested: Eaton Maxar Jan 1/10; Palisades NAIP May 6, 2024 + Maxar Jan 14, 2025;
selected NOAA Jan 28 tiles for both; Eaton NAIP May 6/8 comparisons. NASA raster 1/Jan 9 and
raster 2/Jan 13 provide 40 m radar context for all 157 records. About 61 MB metered raster
ranges plus small exports were fetched. No full NOAA archive or >10 GB transfer was made.

Rights: DINS and third-party NASA product downstream terms remain unresolved; Maxar is NC.
The members-only county LARIAC/DINS layer is excluded. No addresses, owner fields, DINS photos,
raw data, imagery or weights are tracked/published. DATA_LICENSES.md contains the use matrix.

GPU: host RTX 4070, 12,282 MiB, driver 595.91.07, driver capability CUDA 13.2. Loaded modules
and installed driver agree; signed modules load with Secure Boot enabled. PyTorch is not
installed, so its version/build/torch.cuda.is_available() are unavailable. No driver repair needed.

Verification: 32 local pytest tests plus four subtests passed; Ruff passed. Independent frozen
manifest/record/asset/schema validation found zero structural errors. One Affine deprecation
warning is non-failing. New CI is configured but not run remotely because pushing is forbidden;
earlier Phase 1 CI does not certify Phase 2 code.

Frozen local path: `data/processed/emberestimate-pilot-v0.1/` (records.json, manifest.json, assets/,
gallery/, diagnostics.json, imagery_comparison.json, validation.json and implementation/).
Manifest checksum: `bed11b1c7988096a565445e9626c266199a5490ddffacb425f37b1cd6bc33e4d`.
Sources/cache: data/phase2/sources/, regions/, range-cache/. Earlier trial candidates and
pre-release freezes remain under data/phase2/; none were published. The first pre-release freeze
exposed an artificial crop-border issue. It was archived before delivery after padded extraction
and a regression test were added. Do not use archived candidates. No model has been trained.

Git handoff: Phase 2 code/docs are saved as a coherent local checkpoint on main, ahead of the
unchanged origin/main. No Phase 2 push or remote CI run. Recheck git status before continuing.

Final audit: additional Palisades road, NOAA and photometric trials produced zero newly
qualified records. Five exploratory corner/NCC proposals were visually inspected; none was
approved as stationary ground control. The audit tool/config and observations are reproducible,
but are not consumed by the dataset builder. A regression fix lets NCC/LK run when SIFT has
no descriptors; both actual-event regional reports reproduce exactly after it. The frozen
v0.1 data and its 24 hash-verified implementation files remain unchanged.

## Accelerated continuation delivery

The subsequent brief authorizes remaining phases under real-data gates and software fallbacks.
Implemented src/ember_estimate adapters/transforms/splits/samplers/validation; pre/post/difference/
paired compact models; configuration-driven training/checkpoints/evaluation; metrics, calibration,
review flags and engineering timing; illustrative structural loss; eight-page local Streamlit
application; cards, standalone paper/thesis sources, 13-slide outline and future WRF design.

Readiness: 146 review cases inventoried with original/new status and evidence; zero automatic
recoveries. xBD official registration and accepted terms require user action. No actual xBD,
NSI, assessor, pretrained weights or new imagery corpus was acquired. No new pilot version.
Frozen checksum remains bed11b1c7988096a565445e9626c266199a5490ddffacb425f37b1cd6bc33e4d.
Accepted QC Eaton/Palisades remains 11/0; real classifier training and test counts are zero.

Gate D smoke checks use 40/15/15 generated train/validation/test rows. Two tiny models run
three epochs and inference; five synthetic baseline diagnostics are explicitly not research
performance. The RTX 4070 passes torch 2.14.1+cu130 / torchvision 0.29.1+cu130 CPU/GPU/AMP
checks. Thirty-two random-weight engineering cases measure latency/memory/state size and
synthetic epoch timing. Accuracy-efficiency selection remains blocked by data.

Nine hypothetical loss scenarios are not actual LA losses. The app defaults to fictional
shapes/points/probabilities/costs; private QC is loopback-only, with label display disabled
by default. Both manuscript sources are saved and compilation was attempted; an uncached
editor compiler bundle could not be downloaded. No PDF/layout verification is claimed.

Verification: 48 tests plus 12 subtests, Ruff, frozen integrity/schema validation and release
scanner pass locally. New CPU research CI is configured but unverified remotely. No system
drivers, sudo, separate WRF files, data publication or GitHub push. The overall scientific
project remains incomplete. See FINAL_SESSION_REPORT.md for exact results and next actions.

Run the application: `.venv/bin/python -m streamlit run app.py` (127.0.0.1:8501).

## Phase 3 stage R2 — Palisades experiment grid (2026-11-05)

45 runs, 0 failures (08:42–14:03 UTC, RTX 4070, RAM capped at 12 GB), under protocol
revision 2. Binary, 3 seeds, spatial test macro-F1: post-only ResNet-18 0.982 ± 0.002
[0.971, 0.987], Siamese ResNet-18 (separate BatchNorm) 0.982 ± 0.002 [0.968, 0.987],
difference 0.977. Paired minus post-only, pooled, shared block draws: −0.0003
[−0.0052, +0.0032] (spatial) and −0.0056 [−0.0118, +0.0027] (western edge, Maxar pre):
no detectable difference. 3-class macro-F1 0.74; damaged-class recall ≈ 0.3. EfficientNet-B0
and MobileNetV3-small match ResNet-18 within 0.003; ResNet-18 post-only has the lowest GPU
batch-1 latency (0.85 ms). GE01-post variant is higher on validation but transfers worse to
Maxar-pre buildings. Ablations (mask, tier_A only, focal, shift jitter) stay within intervals.
Details: PHASE3_RESULTS.md (round 2). Next: R3 Eaton cross-event test.

## Phase 3 stage R3 — Eaton cross-event test (2026-11-05)

`emberestimate-eaton-v0.1` built with the identical pipeline (D026 sources; 18,428 DINS records
verified; 18,205 cropped, 223 without post imagery listed with reasons; Eaton transfer about
1.57 GB, Phase 3 cumulative about 3.7 GB). Eaton G2 (≤ 2.5% strict per sheet) and G4 pass.
Zero-shot with Palisades weights and temperatures, 3 seeds: post-only ResNet-18 0.976
(NAIP pre) / 0.982 (Maxar pre); Siamese 0.981 / 0.980; selected post-only no-mask 0.981 /
0.988; Siamese EfficientNet-B0 0.987 / 0.991, the > 0.99 case explained by the near-nadir WV03
post image after a leakage check (32 km separation, no shared crops). 3-class 0.73–0.77.
Fine-tuning on Eaton train blocks: +0.010 on only 5 test blocks (secondary, not established).
Next: R4 label audit and final model release.

## Phase 3 stage R4 — label audit and final model (2026-11-05)

Audit: 33 unique buildings where all six post-only/Siamese runs confidently contradict DINS
(19 DINS point on a neighbouring structure, 11 label likely wrong, 2 footprint offset, 1 model
error); 0.1–0.5% of each evaluated set; no labels changed; removing them moves macro-F1 by
+0.001–0.003 (circular upper bound). D025 (validation only): binary `post_only_resnet18_nomask`
seed 42, 3-class `post_only_resnet18` seed 17; frozen with SHA-256 manifests and ONNX exports
(max |Δlogit| ≤ 4.3 × 10⁻⁶ on 200 crops). Next: R5 inference tool, app and loss estimate.

## Phase 3 stage R5 — inference tool, app, illustrative loss (2026-11-05)

`emberestimate predict` (PyTorch/ONNX; GeoJSON with calibrated probabilities and review flags,
no input addresses) reproduces the frozen-crop predictions exactly and runs 266 buildings/s
end to end on the RTX 4070 (195/s ONNX CPU). Final models scored on all 30,286 records; Eaton
predicted destroyed 5,839 vs DINS 5,899. App real-model mode (opt-in, loopback-only, tested)
with map, inspector, galleries and metrics; all 12 pages browser-checked. Illustrative loss
envelopes (hypothetical costs): Palisades $0.69–5.64 B, Eaton $0.79–6.77 B. Next: R6 write-up.

## Phase 3 stage R6 — write-up and pull request (2026-11-05)

PHASE3_RESULTS.md is the final results document (summary, rounds 1–5, limitations and claims).
Model card, data card, responsible use, license register, reproducibility guide, README,
paper, thesis and presentation outline now report the measured Phase 3 results. Paper and
thesis LaTeX reference locally generated plots only; compilation could not be attempted (no TeX
toolchain on this machine). Release audit: 0 findings. Frozen-data validation passes for
palisades-v0.2, palisades-v0.3 and eaton-v0.1 (0 structural errors, all assets verified).
Pull request opened from `phase3-palisades-dataset` into `main`, not merged.

Next (not started): expert adjudication of the 33 audited disagreements, an independent third
event for calibration, partial-damage imagery (higher resolution or oblique), and written
confirmation of DINS reuse terms before any publication of data or weights.
