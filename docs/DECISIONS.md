# Decision log

## 2026-10-26 — D001: Preserve the requested phase gate

The pasted brief explicitly begins with Phases 0 and 1 only. The user's push instruction
authorizes publishing coherent code/documentation; it does not remove the training or licensing
gates. No model, application, paper results or full dataset will be fabricated to fill later phases.

## D002: Minimal CPU-compatible environment

Use standard-library tools initially. Python 3.14.4 is installed; GPU driver is unavailable.
Do not install a CUDA stack or change drivers as part of a read-only audit. Verify a Python
3.11/3.12 geospatial/ML environment when Phase 2/3 becomes appropriate.

## D003: Keep third-party observations local

Ignore all data and outputs except their README files. Publish acquisition code, evidence
summaries, terms and review protocols. Do not publish addresses, inspection photos, coordinates,
restricted imagery, or weights. Source license does not become a repository license.

## D004: Separate sensor roles

Use NASA-derived data for context and controlled auxiliary-feature experiments. Choose
sub-meter imagery for the first building classifier; verify item-level GSD and capture date.
Do not label Maxar, NOAA or NAIP as NASA. Sentinel-1 is an ESA/Copernicus mission; the damage
product is a processed analysis distributed through NASA, not an official inspection label.

## D005: A small public-service pilot is separate from redistributable training data

Use address-free bounded public API records locally and retain the sources' terms evidence.
Maxar imagery is noncommercial; DINS metadata supplies disclaimers without a clear
redistribution grant. The authorized GitHub push contains no source data, photos, rasters or
weights. Resolve intended derivative/publication uses before any such release.

## D006: Record actual query failures and recover explicitly

USDA comma-envelope query returned incorrect geography and is excluded; JSON envelope with
explicit CRS fixed it. Unfiltered USA Structures queries timed out; the indexed California
FIPS filter worked. `PROP_ST` uses full names, so an abbreviation filter's empty result was not
treated as missing buildings. One Maxar timeout was recovered with hash-verified resume.

## D007: Local feasibility established, generalization unproven

50 inspections/53 footprints produced 38 unique associations; 28 rendered pairs were visually
reviewed by Codex, with 20 accepted for feasibility and eight referred to expert review. Accepted
examples are residential/destroyed only. Retain exclusions and structure types; do not infer
five-class accuracy, expert validation, registration precision or broader applicability.

## D008: Separate the two-event evaluation problem from routine random splitting

Two events cannot provide three disjoint event-level development sets. Use an additional
verified external development event or pre-register the exploratory transfer protocol. Never
split neighboring buildings randomly or tune/calibrate on the final held-out fire.

## D009: Verified delivery

Pushed the Phase 0/1 implementation to the user's authorized origin/main. All four GitHub
verification jobs passed on code commit `ece9ec2`. Final handoff update changes documentation
only and skips redundant CI. No model was trained; no separate WRF-SFIRE files were modified.

## D010: Phase 2 scope and no push

The follow-up brief authorizes Phase 2 only and prohibits training/pushing. Preserve WRF-SFIRE.
Commit coherent local work after validation; no remote push.

## D011: Correct GPU diagnosis with host evidence

Sandbox NVML fails, but a read-only host check reports RTX 4070, 12,282 MiB, driver 595.91.07
and driver CUDA capability 13.2. Modules/packages agree. The original failure was sandbox
access, not a broken driver. No driver changes/reboot needed. PyTorch remains absent; CUDA
runtime compatibility is untested and not inferred from NVML.

## D012: Exclude restricted county join; separate source rights

The LARIAC/DINS joined-layer item says members only; do not use its records. ORNL/FEMA
footprints are used with attribution. NASA hosting does not automatically grant third-party
ESA/analyst products CC0. Record unresolved downstream rights rather than inferring them.

## D013: Measured registration and honest failures

Use explicit stable masks, held-out correspondence residuals and fixed provisional pixel/meter
thresholds. Common CRS is not registration. Roof/additional-corridor trials worsened Palisades
results and remain excluded; local outputs are preserved. Regional fits cannot fill missing
local measurements. Of the original 20 Eaton approvals, 19 are measured and one unmeasurable.

## D014: Actual source comparison and NASA context

Eaton retains Maxar Jan 1/10; Palisades uses NAIP May 6 pre/Maxar Jan 14 post. NOAA Jan 28 and
Eaton May 6/8 NAIP are actual comparisons. NOAA/NAIP headers distinguish posting from optical
GSD. NASA dated radar rasters Jan 9/13 provide coarse native-cell/60 m context, not damage labels.

## D015: Fix crop-border artifact before delivery

An early local pre-release freeze exposed artificial nodata borders from shifting an already
trimmed crop. Preserve it under data/phase2/retracted-pre-release-v01 as an invalid trial.
Padded extraction restores neighboring pixels; a regression test covers it. A second pre-release
snapshot was retained before final grid-validation/implementation-copy checks. Neither was
published. Current data/processed/v0.1 QC passes independent integrity/schema checks.

## D016: QC freeze is not completed training-data readiness

The local v0.1 snapshot retains 157 records: 11 accepted, 146 review, zero permanent rejections.
Accepted records are all Eaton/residential/destroyed; none of Palisades passes every local gate.
No major class and only two minor records exist. Keep Phase 2 data-readiness gates open and
training/publication eligibility false. Do not imply full Phase 2 clearance or begin Phase 3.
Keep original classes/types and unmatched/shared/accessory cases.

## D017: External development recommendation without training

Investigate verified xBD santa-rosa-wildfire/socal-fire releases and terms for external
development with event-disjoint LA evaluation. No xBD data/weights downloaded. Two LA fires
cannot supply a three-way event split. No class merge or random neighboring-building split;
a binary sensitivity analysis remains a proposal.

## D018: Audit the requested completion gate separately from training readiness

This supersedes D016's interpretation that training-data readiness is an extra Phase 2
completion requirement. The user's brief requires both events to be tested, review cases
retained, unclear rights marked unresolved, metadata validated and a versioned manifest/tests
delivered. It does not specify a minimum accepted count or require every local QC check to
pass for review records. All requested deliverables and that explicit completion gate are
documented in PHASE2_DELIVERY_REPORT.md. Phase 2 feasibility/QC work is complete; training and
publication eligibility remain false. No record was promoted and no QC threshold was relaxed.

Additional road/NOAA/photometric trials produced zero newly qualified Palisades records.
Five exploratory proposed controls were visually audited and left unapproved because they
did not establish unique stationary ground landmarks. Preserve these unsuccessful trials.
Fix the independent fallback bug that returned early on missing SIFT descriptors; a controlled
shift regression passes, and both real-event regional reports reproduce exactly. Preserve
the immutable v0.1 snapshot and the implementation version that generated it.

Recommend an independently reviewed data-readiness step before Phase 3 training, with accepted
non-destroyed examples, local Palisades alignment/identity, intended-use rights and external
event-disjoint development data. Separate user authorization is required for Phase 3 or push.

## D019: Accelerated continuation authorization and gate D

The new brief authorizes remaining phases and virtual-environment package installation,
including synthetic smoke training when real data fail the gate. It supersedes earlier
Phase-2-only training prohibitions within that scope. It still prohibits pushing, system
driver changes, >10 GB unapproved transfers and WRF-SFIRE implementation. Preserve v0.1.
Readiness inventory: 146 review, zero supported automatic recoveries, real training count
zero. Official xBD registration/terms require user action; implement adapter with generated
format fixtures and continue independent work. Preregister before training. Gate D only;
never present synthetic metrics or random-weight timings as scientific classifier results.

## D020: Complete independent software work while preserving scientific blockers

The accelerated continuation uses 40/15/15 generated train/validation/test rows, never the
11 destroyed-only accepted Eaton examples. xBD-format fixtures are generated, real source
taxonomies remain separate, external evaluation requires protocol/development integrity,
and decoded-image duplicates/overlapping spatial groups are rejected. Inference records
use checkpoint-content model identifiers. No actual xBD release or pretrained weights acquired.

Official CUDA 13.0 wheels work with Python 3.14.4 and the RTX 4070; all packages stay in
.venv, with no system driver change. Thirty-two engineering cases characterize random-weight
feature encoders with a common task head, not stock ImageNet networks or learned accuracy.
Do not select a scientific model from latency alone. Cost/ratio/probability sensitivity
envelopes are hypothetical and not calibrated loss intervals or actual LA values.

The eight-page application defaults to fictional data and keeps private QC local, with
official-label display disabled by default. Paper/thesis drafts contain measured QC/software/
engineering evidence and explicit unmeasured scientific results. Built-in compilation failed
because the uncached compiler bundle could not be retrieved; retain sources, no PDF claim.
Cards/reproducibility/release scan and future WRF-SFIRE design are delivered. The overall
research project remains incomplete and no push is authorized.

## D021: Phase 3 Palisades source pairing and uniform-pre training design

User-approved 2026-11-04 after a full Maxar STAC coverage audit of all 12,081 Palisades DINS
records (`data/phase3/palisades/maxar_coverage.json`). Exactly one pre-fire Maxar acquisition
intersects the DINS extent: WV03 `10400100A17B5900` (2024-12-21, 0.35 m GSD, 20.0° off-nadir,
view azimuth 304°). It covers only 1,747 western-edge records (361 destroyed). It is paired
with WV03 `10400100A0B73800` (2025-01-15, 0.34 m, 20.6°, azimuth 270°); the v0.1 post image
`10400100A06B8000` looked from azimuth 38°, so buildings lean the opposite way. GE01
`105001004042BF00` (2025-01-16) fills post crops that `A0B73800` does not fully contain.
The latest NAIP over Palisades is 2024-05-06 at 0.6 m (USDA raster IDs locked; Planetary
Computer only holds 2022), so it is both the newest and a genuinely pre-fire vintage.

Because the Maxar-pre zone is ~21% destroyed and the rest ~63%, pre source is confounded with
the label. The main training set therefore uses NAIP 2024 as pre for every building ("uniform
pre"); Maxar-pre crops are a separate ablation/test set only. Pre crops are histogram-matched
to post radiometry per block, `pre_source` is metadata and never a model input, and a
pre_source-only classifier is reported as a shortcut check. The western-edge Maxar zone is
forced into the spatial test split. Post-only is the mandatory first baseline.

Imagery is read as 937.5 m UTM blocks (3,072 Maxar pixels) with a 78.125 m overlap margin,
aligned to the native 0.30517578125 m Maxar posting, through a separate Phase 3 range cache
capped at 10 GB; the Phase 2 1 GB cache is unchanged. NAIP blocks are exported at native
~0.6 m and upsampled locally at crop time. Footprints: ORNL/FEMA USA Structures with
point-in-polygon then single-footprint-within-10 m; Microsoft ML footprints (2026-02-03
release, per-feature vintage unknown) only for ORNL-unmatched points, always flagged.

## D022: Automated Phase 3 QC tiers replace per-record manual acceptance

Manual acceptance does not scale to 12,081 records, so v0.2 assigns tiers automatically from
measured quantities only (never from imagery-derived damage). Constants live in
`src/emberestimate/phase3.py`; all records are kept.

- **tier_A**: assoc_status `clean_match` or `single_nearby_10m`; local held-out registration
  RMS ≤ 1.0 m in a 40 m (132 px) window; crop nodata ≤ 5% (worse of pre and post).
- **tier_B**: regional block alignment accepted; any footprint except `missing_footprint`;
  nodata ≤ 20%.
- **review**: everything else; retained, never trained on.

"Regional accepted" is pre-committed here, before inspecting tier counts: the existing
stable-reference estimator (SIFT / mutual NCC / forward-backward LK, translation, every third
tie held out) measured per block and per (pre source, post source) pair, with held-out RMS
≤ 1.2 m (two native NAIP pixels) and ≥ 9 ties. The stable mask is label-independent: valid
pre∩post pixels minus every ORNL/Microsoft footprint (3 m buffer) and every DINS point (10 m),
regardless of damage. The Phase 2 `alignment_status` thresholds (≤ 0.5 m accept) are still
reported but do not gate tiers.

Crops are 224 × 224 px at the native Maxar posting 0.30517578125 m (68.4 m), centered on the
footprint centroid in post-image coordinates; pre is shifted onto post using the local shift
when local registration is measurable, else the regional shift, else none. NAIP is bilinearly
upsampled from its ~0.6 m export. Pre crops are histogram-matched to post per block and per
source pair on stable pixels (never per crop, which would copy a building's post-fire
appearance into its pre image); unmatched pre is stored alongside as `pre_raw`. Missing
footprints use a fixed 15 m square; `multi_nearby` uses the nearest candidate and records the
candidate count. Splits: 500 m cells, all cells overlapping the Maxar A17B5900 footprint forced
to test, remaining cells 70/15/15 by cell with the destroyed ratio within ±5 points (seed
20250107); buildings within 50 m of a higher-priority split (test > val > train) go to an
unused buffer group. Eaton is untouched and remains the cross-event test.

## D023: Coarse alignment gates eligibility; fine registration becomes a diagnostic

Decided 2026-11-04 by the user after the fine-registration diagnostic on the first 28–37
(western, wildland) blocks, **before any tier counts by label, contact sheets or training**.
That diagnostic found the existing stable-reference estimator unmeasurable on nearly every
wildland block pair, including same-sensor Maxar→Maxar: May NAIP, December low-sun terrain
shadow and burned chaparral leave too few consistent ties. The task is building-level damage
classification on 224 px (68.4 m) crops, where a 1–3 m offset does not change whether a
house is destroyed, so precise alignment must not decide training eligibility. The estimator
is not tuned further. D022's tier thresholds are replaced for eligibility; its crop geometry,
labels, histogram matching and split rules stand.

1. Fine registration (regional per block and 40 m local) is still measured and recorded per
   record (`regional_registration`, `local_rms_m`, status) as a diagnostic only.
2. Coarse alignment per block and (pre, post) source pair: phase correlation of
   gradient-magnitude images at 1/4 resolution over the D022 label-independent stable mask,
   with a Hann window. Recorded: `coarse_dx_m`, `coarse_dy_m` (east/north, post minus pre),
   `coarse_shift_m`, peak response. **Confidence passes** iff the peak response ≥ 0.05 and at
   least 3 of 4 block quadrants, measured independently, agree with the block estimate
   within 1.5 m. When it passes, the coarse shift is applied to pre crops; otherwise the
   coarse result is `unmeasurable` and crops fall back to georeference (no shift).
3. Tiers (eligibility):
   - **tier_A**: `clean_match` or `single_nearby_10m`; coarse confidence passes;
     |coarse shift| ≤ 5 m; nodata ≤ 5%.
   - **tier_B**: any footprint except `missing_footprint`; nodata ≤ 20%; |coarse shift| ≤ 10 m
     or coarse unmeasurable (georeference fallback).
   - **review**: `missing_footprint`, nodata > 20%, confident |coarse shift| > 10 m, or the
     crop clearly off-building (automated proxy: rasterized footprint mask covers < 50% of the
     footprint area). Off-building pairs found by visual contact-sheet review are reported,
     not silently re-tiered.
4. Fine-registration results are reported separately for urban and wildland blocks. A block
   is "urban" iff it holds ≥ 100 DINS records (≈ 114 per km² of block core), fixed here before
   results. If urban blocks register well this is reported; tiers do not change because of it.

## D023a: Tier on coarse-shift consistency, not magnitude; GE01-post ablation variant

User correction, 2026-11-04, made before any tiers were assigned or labels inspected
(label-free coarse statistics only: NAIP→WV03 `A0B73800` blocks shift ~4–7 m, NAIP→GE01
~0.6 m). D023's ≤ 5 m tier_A and ≤ 10 m tier_B magnitude rules wrongly used the raw coarse
shift. That shift is applied to pre crops, so a large but consistent offset is corrected and
harmless; what matters is whether one translation describes the whole block.

- **tier_A**: `clean_match` or `single_nearby_10m`; nodata ≤ 5%; coarse confidence passes
  (D023 definition); **and block shift consistency**: every quadrant sub-window with enough
  stable pixels gives a shift within 2 m of the block shift (`quadrant_spread_m` ≤ 2.0, the
  largest quadrant-to-block distance). Shift magnitude is not a criterion.
- **tier_B**: any footprint except `missing_footprint`; nodata ≤ 20%; coarse confident, or
  georeference fallback when unmeasurable. No magnitude cap.
- **review**: unchanged otherwise (`missing_footprint`, nodata > 20%, mask < 50% of footprint).
- Confident shifts > 15 m are flagged `large_shift` and shown for contact-sheet review; the
  flag does not change the tier.
- Logged per record: `coarse_dx_m`, `coarse_dy_m`, `shift_confidence` (peak response and
  agreeing quadrants), `quadrant_spread_m`, `post_source`.

A third crop variant, `ge01_post`, uses NAIP pre and GE01 `105001004042BF00` post wherever its
crop is fully valid (99.2% point coverage; falls back to WV03 otherwise, flagged), with the
same records, cells and splits as `uniform_naip` (WV03-first post, the main set). Phase C
compares the two on validation only, never on test. This requires GE01 blocks for every
block it covers, not only the 22 gap-filling blocks; the added transfer is printed before
download and stays far below the 10 GB cap.

## D024: Exclude unverifiable small structures; split by imagery block; redefine G3

User decision, 2026-11-05, made **after the Phase B gate check (G2 and G3 failed) and before
any model training**. Neither change uses labels to choose a threshold: the structure types and
the 60 m² area come from the visual failure pattern (small accessory/vehicle footprints that
are not visible at 0.3 m), and the split unit is the existing imagery block.

1. **Tier exclusion (G2 fix).** Any record whose DINS structure type is `Utility Misc
   Structure`, `Motor Home`, `Mobile Home Single Wide`, `Mobile Home Double Wide` or `Mobile
   Home Triple Wide`, or whose footprint area is < 60 m², is tier `review` in every variant,
   regardless of D023a. No DINS label is changed; the motor home recorded `No Damage` whose lot
   is empty post-fire (`palisades-d0429accf4e57d95`) stays as-is and is noted as a
   label/visibility mismatch.
2. **Block-level splits (G3 fix).** The split unit is the 937.5 m imagery block, not the 500 m
   cell, so no block spans two splits. Every block whose core overlaps the Maxar A17B5900
   footprint goes to test. Remaining blocks are split 70/15/15 by buildings with the destroyed
   ratio balanced (target ±5 points, fixed seed 20250107); if blocks cannot reach ±5 points,
   the closest assignment is used and its gap reported. The 50 m cross-split buffer (test >
   val > train) is kept. Phase C bootstrap CIs resample blocks.
3. **G3 redefined.** (a) A logistic model on model-visible acquisition metadata
   (pre_source, post_source, coarse-shift confidence) → y_binary has out-of-fold AUC ≤ 0.65;
   and (b) a block-id-only model fitted on train blocks scores AUC ≤ 0.60 on test blocks.
   block_id, assoc_status and the old combined AUC are still reported as context.

The frozen v0.2 is kept unchanged. The D024 rebuild is a new version,
`emberestimate-palisades-v0.3`, reusing v0.2's crop files by hard link (identical bytes and
hashes, no extra disk) with new tiers, splits, records and manifests.

## D026: Eaton cross-event dataset sources (evaluation only)

Chosen 2026-11-05 from the Eaton Maxar coverage table over all 18,428 Eaton DINS records
(`data/phase3/eaton/maxar_coverage.json`), before any Eaton crop, tier or prediction was
inspected, and mirroring the Palisades main setup (D021): NAIP 2024 pre for every building
(`uniform_naip`), a low-off-nadir WV03 post as primary and GE01 as gap fill.

- Post primary: WV03 `10400100A07CE400` (2025-01-14, 0.32 m GSD, 9.4° off-nadir, 0% cloud;
  12,241 records). Fill: GE01 `1050010040277300` (2025-01-10, 0.42 m, 7.2°; 18,205 records).
  Its one 47%-cloud tile holds 2 records, both inside WV03 coverage; the fill tiles are 0–12%.
- `maxar_pre` variant: WV03 `10400100A17E8600` (2025-01-01, 0.36 m, 23.8°; 12,241 records)
  as pre with the same post, as Palisades' Maxar-pre test set used its main post.
- NAIP: every 2024 quarter-quad (flown 6 and 8 May 2024), all pre-fire.
- Footprints: ORNL/FEMA, Microsoft fallback from tiles 023012311 and 023013200.
- Same D022–D024 rules, 937.5 m blocks and 50 m buffer. Eaton never selects a model, a
  threshold or a temperature. The 40 `Inaccessible` records have no damage label: they are kept,
  tiered `review` and excluded from every metric.

## D025: Final model selection (validation only)

Made 2026-11-05 after rounds R2–R3, from **Palisades validation macro-F1 only** (mean over seeds
17/23/42); no test, western-edge or Eaton number was used. Rule (protocol revision 2, user
brief): best mean validation macro-F1; among configurations within 0.005 of it, the lowest
median GPU batch-1 latency (RTX 4070, fp16); latencies within 5% are treated as a tie (timing
noise), broken by fewer parameters and then higher validation macro-F1; the seed with the best
validation macro-F1 is released. Candidates share the main validation rows (uniform_naip,
tier_A + tier_B): the tier_A-only ablation (different validation rows) and the GE01 variant
(different images) are excluded. Loss/augmentation ablations share their base architecture's
latency.

- **Binary: `post_only_resnet18_nomask`, seed 42.** Best mean validation was the Siamese
  ResNet-18 (0.9840); ten configurations are within 0.005. The two post-only ResNet-18s are
  fastest and tied (0.82 vs 0.85 ms); the no-mask one has 3,136 fewer parameters. Validation
  0.9834 ± 0.0028 (seed 42: 0.9873). The released model ignores the footprint mask; footprints
  still define the crop centre and every review flag.
- **3-class: `post_only_resnet18`, seed 17.** Validation 0.7909 ± 0.0147; the Siamese (0.7846)
  is outside the tolerance.

The choice is consistent with, but not driven by, the test finding that paired inputs give no
measurable gain. Releases: `outputs/release/final_model/` and `final_model_3class/` (local,
SHA-256 manifests, ONNX parity check < 1e-4 on 200 test crops).


<!-- D027–D032 were recorded in the main checkout as D021–D026 during the reading work;
renumbered on codex/active-fire-forecasting-app because Phase 3 already uses D021–D026. -->

## D027: Record a proposed active-fire research roadmap without changing experiments

On 2026-11-29 the user requested literature and a roadmap after an advisor discussion.
RESEARCH_ROADMAP_2026-11-29.md recommends investigating whether time-available dynamic
exposure improves eventual residential-destruction forecasts across unseen fires. It is a
proposal: target, timing evidence and event roles still need to be settled before amending
the preregistered protocol or running real-data experiments. Final inspections alone do
not support a timed-ignition target. Palisades cannot be both tuned-on development data
and an untouched final test. Public tabular resources require a separate provenance,
quality and intended-use audit; they do not clear the frozen image pilot's blockers.
No external code run, dataset archive acquisition, training, WRF-SFIRE change or push occurs
in this documentation-only research task. Citation/access limitations are retained in the
roadmap, including abstract-only verification of WUI-CAST.

## D028: Assemble a local reading collection and distinguish unavailable full text

The user requested papers in a project folder named `papers to read` and simple summaries.
Download and validate the 15 accessible PDFs, retain sources/versions/SHA-256 hashes and
failure evidence, and provide summaries/read-focus notes for all 16 roadmap entries.
DamageMap's checked publisher, UNDRR and author-upload routes returned HTTP access errors;
retain links and state that its PDF is missing rather than substituting another artifact.
The WUI-CAST PDF is now accessible: selected methods distinguish newly reported buildings
from newly ignited buildings and cumulative-report agreement from forecast evaluation.
Keep reading copies local through folder-level ignore rules. No source dataset/model
acquisition, real-data experiment, separate WRF-SFIRE modification or GitHub push occurs.

## D029: Publish the requested reading documentation on a dedicated branch

The user's follow-up explicitly authorizes pushing the reading collection to GitHub,
superseding earlier no-push instructions for this scope. Local main was seven commits
ahead of origin/main, so publish the requested documentation alone on
`codex/research-reading-guide-2026-11-29`, based on remote main. Commit
`3a1761e86563f6fec706bff9aa96299244ee6b16` contains the roadmap, reading guide/index,
source manifest, local-PDF ignore rules and a root README link. Online source links make
the index usable without local PDFs. Verified the remote branch hash and unchanged main.
The downloaded reading copies and seven earlier implementation commits remain local.
No PR merge or broader release was performed.

## D030: Narrow the immediate reading task to three core and two supporting papers

The user requested analysis of all 15 downloaded papers and a shortlist of five or fewer.
Prioritize active-fire building-risk relevance, empirical/methodological support, practical
reuse and distinct contribution to the reading set rather than citation count. Recommend
close reading of original entries 05, 04 and 03, with selected sections of 02 and 07.
The focus guide records a selection/defer decision for each of the 15 available full texts;
DamageMap remains an explicitly unavailable-PDF/source-description case outside that count.
Retain all originals and add five hash-matched, locally ignored copies in a focused folder.
Synchronize reading priorities and preserve the distinction between a literature judgment,
a novelty claim and an adopted experiment protocol. No new GitHub push is part of this task.

## D031: Deliver a single detailed PDF companion for the five-paper shortlist

Interpret the user's follow-up PDF request in the context of the just-selected five
papers. Deliver a 20-page original study guide, not a concatenation of the source articles,
with detailed summaries, plain-language methods, findings, limitations, critical reading
questions and proposed applications. Mark fictional examples and project proposals, retain
preprint/version distinctions and cite source PDF sections/pages and original DOI links.
Reported Palisades validation values and WUI-CAST report-based denominators are checked
against the local full texts. Render and inspect every page via contact sheets and detailed
views, verify text bounds and navigation, and retain a Markdown companion for editing.
No model training, scientific performance claim, original-PDF modification or push occurs.

## D032: Publish the study guide and five-paper shortlist on the existing reading branch

On 2026-11-30 the user explicitly requested pushing the PDF and shortlist. Update the
existing `codex/research-reading-guide-2026-11-29` branch using an isolated clean checkout.
Publish eight scoped files: root navigation, roadmap priority link, reading index/guide,
selection manifest, focused shortlist and the PDF/Markdown study-guide pair. The original
article PDFs remain local. Check the exact PDF hash, 20 pages/bookmarks, links, selection
order, commit scope and whitespace. Commit `83539064c9c464d5fe07e95132dd2ff43050793b`
was pushed and verified against the remote ref. Main and the separate Phase 3 worktree
are untouched. No merge or broader implementation release is inferred from this request.

## D033: Start the active-fire branch from Phase 3 with a staged, gated plan

On 2026-11-30 the user asked to start the advisor-suggested active-fire work on a new branch.
`codex/active-fire-forecasting-app` is based on `phase3-palisades-dataset` (`2afaeb9`); the
eight documentation files of `codex/research-reading-guide-2026-11-29` are brought in by
per-file checkout because that branch is based on the old `origin/main` and must never be
merged. The reading decisions are renumbered D027–D032 (Phase 3 holds D021–D026). Target:
eventual DINS destruction given information available at forecast time *t*, scored only on
buildings outside the fire area known at *t*; building ignition time is not a target because
no building-level timing exists for Palisades or Eaton. Work proceeds in gated stages (static
baseline, timing-data audit, dynamic features, protocol revision 3 and a single held-out
test, then the app); fire roles must be fixed before dynamic results are seen. Evidence and
plan: ACTIVE_FIRE_REVIEW.md, ACTIVE_FIRE_START.md. This is a plan, not a protocol change: no
experiment, download, external code run or push has occurred, and protocol revision 2 still
governs Phase 3.

## D034: Phase 4 inputs, fire roles and protocol revision 3

On 2026-11-30 the user fixed the fire roles (Palisades development, Eaton test), authorized
the Farajpoor feature-table download and asked for all stages in one pass. The inputs are
account-free and each carries its NOAA archive creation time: GOES-18 FDC, VIIRS I-band
enterprise active fires and HRRR wind (about 1.0 GB total). WFIGS has no timed perimeters
for these fires and the NIFC incident server returned 404, so fire position at time *t* comes
only from satellite detections. Static features are restricted to sources computable
identically for both fires (USA Structures, 3DEP, LANDFIRE). Assessor fields are excluded:
in the Stage 1 replication they add nothing (0.754 vs 0.752). Protocol revision 3 (target,
at-risk rule, fixed models without tuning, primary metric) was committed before any Phase 4
model was fitted. Stage 1 replicated the published Palisades logistic model (fold AUC 0.754
vs 0.756) with a 100% match rate.

## D035: Amendment 1 — add a regional secondary population before the Eaton test

Palisades development showed that inside the DINS-only population the unfitted distance
ranking scores below chance (0.47), because DINS is conditioned on the eventual burn area.
Before any Eaton score, a secondary population was registered: uninspected residential
USA Structures footprints of at least 60 m², more than 15 m from any DINS point, in the fixed
query box, labelled not destroyed. The primary analysis was not changed.

## D036: Eaton scored once; the primary hypothesis is not supported

Final models were refitted on all Palisades at-risk rows and Eaton was scored once (a lock
prevents a rerun). Primary result, inspected buildings, SD − S logistic: +0.011 (95% block
interval −0.033 to +0.033), with every model at mean AUC 0.50–0.58, so the hypothesis is
**not supported**. In the regional population, fire information ranks buildings
(boosted SD 0.718, distance 0.657) while static models reverse (0.27–0.33) because they learn
fire-specific geography. In an exploratory comparison, boosted SD is not reliably better than
distance (+0.06, interval −0.03 to +0.15). Probabilities do not transfer (calibration slope
0.2–0.4), so the forecast replay shows rankings. All numbers are reported in
ACTIVE_FIRE_RESULTS.md. Predictions, maps and app views stay local, because DINS terms
remain unconfirmed.

## D037: Revision 4 — more fires, one held-out test fire

On 2026-12-10 the user asked for more fires, "especially Southern California", and a more
accurate model. The CAL FIRE DINS statewide share lists every inspected fire since 2013.
Fires before 2018-11 are excluded because no fire-detection archive covers them (GOES-16 was
moving to 75.2 W during the December 2017 fires; GOES-17 data start in late 2018), and the
public VIIRS enterprise archive starts in February 2024, so older fires are GOES-only. The
rule (Southern California counties plus Kern, discovered 2018-11 or later, ≥ 20 destroyed
structures) gives 20 fires. Mountain (Ventura, November 2024) is the new held-out test fire,
picked before any feature table was built as the largest Santa Ana fire not yet used; Eaton,
already tested once under revision 3, becomes development data. Revision 4 of the protocol
was committed before any multi-fire model was fitted.

## D038: Portable features only, and density from footprints plus DINS points

Footprint layers are drawn from imagery of varying dates. For a fire before that imagery, a
destroyed and not-rebuilt home can be missing, which would leak the outcome through
footprint area or local density. Revision 4 therefore drops footprint area, counts density
over footprints plus every DINS point with no footprint within 20 m, and reports the
footprint match rate of destroyed and surviving records for every development fire. Absolute
elevation and aspect are dropped from the new feature set because they encode where one fire
burned rather than why (in revision 3, static models reversed on Eaton).

## D039: Primary population for revision 4 is regional

Revision 3 showed that inside the DINS-only population distance to the fire ranks below
chance, because inspection follows the eventual burn area. A forecaster ranks every home in
the area, so revision 4 makes the regional population primary and keeps DINS-only as
secondary. This choice is disclosed as informed by revision 3 results.

## D040: Seven small fires excluded before the heavy downloads; one extra HRRR run for Palisades

The registered rule keeps a fire only with at least 20 destroyed and 20 not-destroyed
residential DINS records. On 2026-12-10, before the satellite and weather inputs of the
remaining fires were downloaded, a statistics query on the DINS share (counts only, no
records) gave, for residential records excluding "Inaccessible": Saddleridge 13 destroyed,
Lake 12 destroyed / 3 not destroyed, Bond 9, Border 32 7, Highland 13, Nixon 13, Franklin 7
destroyed. These seven keep `role="excluded"` in the registry and are neither downloaded
further nor built (Saddleridge, Lake and Bond had already been downloaded; those files stay
local and unused). The study therefore has 12 development fires (Woolsey, Sandalwood, Tick,
Valley, Bobcat, Coastal, Fairview, Borel, Bridge, Airport, Palisades, Eaton) and the test fire
Mountain. The `eligible_fire` flag re-checks the rule on every built buildings table.
Disclosure: the same counts query listed the test fire, so its residential class counts
(179 destroyed, 1,035 not destroyed) were seen; they only confirm that Mountain meets the
registered rule, and no feature, model or setting depends on them.

The shared Palisades/Eaton HRRR directory starts with the 17:00 UTC run of 7 January 2025, so
the first Palisades issue time (19:00 UTC) had no even-hour run initialised at least 2 hours
earlier. Rather than use the odd-hour 17:00 run, the 16:00 and 14:00 UTC runs (leads 3/5/7,
cropped to the Palisades DINS extent + 25 km) were downloaded so the registered even-hour rule
holds for every issue of every fire; `Winds.run_for` raises when no even-hour run is eligible.

## D041: Pooled training weights are rescaled to mean 1 before each fit

Revision 4 registers relative row weights (1/√(at-risk rows) per fire, total √rows per fire
when a fire is subsampled to 100,000 rows). Used as given, the weights of a pooled training set
sum to a few thousand over about a million rows, which multiplies the effect of the fixed
revision 3 hyperparameters (`l2_regularization=1.0` of the boosted trees, `C=1.0` of the
logistic model) by more than a hundred. `pooled.fit` therefore divides the weights by their
mean, so only their ratios matter and the hyperparameters keep the scale they had with
unweighted Palisades rows (tested: predictions are identical when all weights are multiplied
by 1e-4). Decided and implemented before any revision 4 model was fitted.

## D042: Within-Palisades cross-validation uses every training-fold row

The 100,000-row cap of revision 4 applies to the fires pooled into a training set. In the
within-Palisades block cross-validation (the `R3_palisades` out-of-fold scores and both arms of
the Palisades experiment) every Palisades training-fold row is used, as in revision 3, and the
"plus other fires" arm adds the other development fires' capped samples with their registered
weights. The two arms then differ only by the added fires; capping Palisades in one arm only
would confound the comparison with training size. Decided before any model was fitted.

## D043: Fires with no at-risk homes at the first forecast drop out

Sandalwood (2019) and Coastal (2022) pass the residential size rule, but at their first issue
time every building in their study area was already inside the detected fire area (2 km GOES
pixels over small, fast fires), so they have no at-risk rows: nothing to forecast, score or
train on. They are reported as `fires_without_at_risk_rows` and leave 10 development fires.
Tick, Valley and Fairview have one eligible issue time each and count in the mean over fires as
registered. Found when the first leave-one-fire-out run stopped on an empty fire, before any
result was produced.

## D044: Model selected on the development fires: V4_ensemble

Leave-one-fire-out over the 10 development fires with at-risk rows, regional population,
mean ROC-AUC over fires (500 block resamples): distance 0.729, R3_palisades 0.712, R3_pooled
0.802, V4_logistic 0.790, V4_hgb 0.809, **V4_ensemble 0.827** (95% interval 0.803–0.852).
By the registered rule V4_ensemble is the final model. V4_ensemble minus distance: 95%
interval 0.053 to 0.160; minus R3_palisades: 0.084 to 0.151. In the inspected population no
model beats distance (V4_ensemble 0.501 vs distance 0.564; interval of the difference −0.135
to 0.034). Within Palisades (block cross-validation, regional) the new features trained on
Palisades alone score 0.963 against 0.957 for the revision 3 model (interval −0.007 to
0.035); adding the other fires gives 0.940 (−0.034 to 0.008). Recorded before Mountain was
scored.

## D045: The app offers the earlier model and opens Palisades on it

After Mountain was scored (2026-12-10 16:23 UTC), an exploratory check of the Compare page's
scorecard (each home judged on its last forecast before the detected fire reached it, warning
list = top 25%) showed that on Palisades the new model, which never saw Palisades, caught 15%
of destroyed homes among all homes (13% among inspected homes), below a random list, while
the earlier model, trained on other Palisades neighbourhoods and scored out of fold, caught
84% (41%). Hour by hour, the new model's ranking in Palisades' first 12 hours averages 0.63
against 0.94 for the earlier model and 0.62 for distance; its 0.80 Palisades average comes from
later hours in which only 19–41 of the homes still ahead were destroyed. On every other fire and on Mountain the new model ranks better.

Decision: every multi-fire bundle carries three rankings (new model, earlier model, distance)
with labels. A fire opens on the model that learned from that fire when one exists (only
Palisades, through the earlier model's out-of-fold scores), otherwise on the new model; the
Palisades page says so in a note and the other two rankings are one click away. The rule
depends on how each model was trained, not on its score on the fire shown. The registered
results are unchanged; the scorecard numbers are exploratory and reported as such in
ACTIVE_FIRE_RESULTS.md.

## D046: Revision 7 model chosen by four pilots on the development fires; Camp is the test fire

Exploratory, before revision 7 was registered and before any Camp input was downloaded.
Leave-one-fire-out over 11 development fires (revision 4's fires with at-risk rows plus
Mountain), mean ROC-AUC over fires in the regional population; "large fires" = Woolsey,
Airport, Mountain, Palisades, Eaton (`scripts/active_fire/v7_pilot.py`; scores in
`data/active_fire/multi/v7_pilot/`, summaries in `reports/active_fire/v7_pilot_summary_*.json`).

- Pilot 1 (four target fires): class balance inside each fire with fire totals √(destroyed
  homes) lowered boosted trees from 0.819 to 0.795; equal fire totals gave 0.814.
- Pilot 2 (all fires, 11 variants): revision 4's ensemble refitted with Mountain in training
  0.837 (large fires 0.840). Class-balanced, equal fire weights for both members 0.845, but
  the gain is Woolsey alone (0.779 → 0.870; the other ten fires average 0.843 for both).
  Stronger regularisation (0.820), more monotone constraints (0.829) or no issue-level
  features (0.820) did not beat the boosted trees' 0.826; within-issue rank features gave 0.831.
- Pilot 3 (balanced weights with other feature sets): logistic on `V4` + boosted trees on
  `V4` plus rank features, probabilities averaged: **0.856** (large fires 0.862), better than
  revision 4's ensemble on 8 of 11 fires (worse on Eaton and Fairview by 0.006 each), 0.855
  vs 0.843 without Woolsey; destruction-weighted AUC 0.831 vs 0.808, first 12 hours 0.836 vs
  0.803, arrival scorecard recall 78.6% vs 76.7%. Both members with ranks: 0.854 (Palisades
  0.762); boosted trees alone 0.851.
- Pilot 4 (issue-stratified conditional logistic on within-issue pairs): linear 0.824, with
  ranks 0.829, additive splines 0.800; no gain over the balanced logistic (0.822, 0.827);
  inspected population 0.555, 0.564 and 0.501.
- Inspected population: revision 4's ensemble 0.510, distance 0.567, the chosen model 0.578
  (both members with ranks 0.587). No variant clearly beats distance there.

Decision: the pilot 3 winner is fixed as `V7_ensemble` (highest mean over all fires and over
the large fires among about 35 variants and averages). Because it was picked on these fires,
its development lead over revision 4 is optimistic; the registered test decides.

Test fire: Camp (2018, Butte County), the most destructive California fire with a GOES-16
record and from a region absent from the development set; the main branch has not used it
(its revision 5 test is the Park Fire). Seen before registration: DINS incident `CABTU
016737` with damage-class counts over all structure types (18,804 destroyed, 4,066 no damage,
754 affected, minor or major) and the WFIGS discovery time (14:29 UTC) and origin. Expected
download about 0.5 GB (GOES files shared with Woolsey are hard-linked), keeping the ledger
under the 9.5 GB script budget.

## D047: Attribute detections by shared pixel edges too (revision 7, amendment 1)

The Camp build audit (detections and reached counts only, no outcomes) showed 1,005 of 7,304
GOES-16 detections attributed and only 260 of 25,328 homes reached in 36 hours. Every
detection in the box was within 30 km of the origin, so the fire was there; the causal
clustering was not following it. At Camp, GOES-16 pixel centres are 3.9 km apart east to west
and 3.1 km north to south. The link radius (3.5 km) was set on the Los Angeles fires, where the
steps are 2.3–2.9 km (Woolsey, also GOES-16 in 2018, is borderline at 3.5 km). The chain could
only grow north–south, while the fire ran west to Paradise.

Decision: keep the radius rules and add one link, fixed on geometry before its effect was
computed: a detection joins when its pixel shares an edge with an attributed pixel available
no later than itself. Corner contact does not count, so no diagonal or long-range links are
added. Neighbouring pixels share their corners exactly (same grid points, same projection), so
the test is exact matching of corners rounded to the metre.

Effect, all fires: Camp 7,304 of 7,304; Woolsey 6,244 instead of 6,234 (the 10 added are later
scans of pixels already in Woolsey, now joined a few minutes earlier through a neighbour; the
318 detections still excluded lie a median 3.4 km from the Hill Fire's origin); Tick, Valley,
Bobcat, Fairview, Borel, Bridge, Airport, Mountain, Palisades and Eaton identical. Woolsey and
Camp rebuilt; the revision 7 development evaluation rerun (D048). Revision 4 (including its
Mountain test), revision 3 and the revision 7 pilots are not rerun: their fires other than
Woolsey are unchanged and Woolsey's change is 10 early scans. Recorded as protocol revision 7,
amendment 1, before any Camp score.

## D048: Revision 7 development results (after amendment 1, before the Camp test)

Leave-one-fire-out over the 11 development fires with the rebuilt Woolsey
(`scripts/active_fire/v7_models.py`, 500 fire-stratified block resamples), recorded before
any Camp score. Not blind: the model was chosen on these fires (D046).

| Population | V7_ensemble | V4_ensemble | distance | V7 − V4 (95% interval) | V7 − distance |
|---|---|---|---|---|---|
| Regional (primary) | 0.855 (0.831–0.876) | 0.832 (0.811–0.855) | 0.726 | +0.009 to +0.034 | +0.086 to +0.177 |
| Inspected | 0.580 (0.539–0.620) | 0.502 (0.456–0.557) | 0.567 | +0.032 to +0.119 | −0.028 to +0.072 |

Regional, also: Recall@10% 58.8% against 51.2% (distance 38.8%), destruction-weighted AUC
0.830 against 0.804, first 12 hours 0.836 against 0.799, arrival scorecard 78% against 77%.
V7_ensemble leads V4_ensemble on 9 of 11 fires (behind on Fairview, 0.957 against 0.964, and
Eaton, 0.722 against 0.748). Members: V7_logistic 0.822, V7_hgb 0.847.

The first run, before amendment 1, gave V7_ensemble 0.856 and V4_ensemble 0.837 (V7 − V4
+0.006 to +0.030; kept as `reports/active_fire/v7_development_*_before_D047.json`). Woolsey
itself barely moved (V7 0.870 → 0.871, V4 0.779 → 0.780); the other fires moved by up to a few
thousandths because revision 4's random training sample depends on Woolsey's rows. Fits of
these pooled models therefore jitter by about 0.005 from small data changes.

Web app (as registered): bundles built from `scores_v7_<population>.parquet` carry both pooled
models ("New model" = V7_ensemble, "Last round's model" = V4_ensemble). Until the Camp test is
scored, last round's model stays the default; the Results page shows the development table
with the warning that its lead is optimistic, and Camp locked.

## D049: Camp test (revision 7): primary hypothesis not supported

Scored once at 2026-12-10 19:04 UTC (`scripts/active_fire/camp_test.py`; lock
`reports/active_fire/camp_test.json`), both models refitted on the 11 development fires.
Regional population: 25,318 homes, 13,861 destroyed, 27 eligible issue times
(2018-11-08 07:00 to 2018-11-09 09:00 local time).

| Regional | V7_ensemble | V4_ensemble | distance | R3_palisades |
|---|---|---|---|---|
| Mean AUC over issue times (registered) | 0.828 | 0.817 | 0.793 | 0.764 |
| Recall@10% | 42.5% | 33.9% | 21.9% | 37.8% |
| Destruction-weighted AUC | 0.548 | 0.576 | 0.782 | 0.671 |
| First 12 issue times | 0.767 | 0.744 | 0.873 | 0.735 |
| Arrival scorecard, top 25% (recall) | 18.1% | 20.3% | 42.9% | 35.3% |

- **Primary:** V7_ensemble − V4_ensemble = +0.011, 95% interval −0.011 to +0.035 (82% of
  resamples above 0). **Not supported.**
- **Secondary:** V7_ensemble − distance = +0.035 (−0.089 to +0.146); V4_ensemble − distance
  +0.024 (−0.087 to +0.132). Inspected population: V7 0.562, V4 0.557, distance 0.496,
  R3 0.531; V7 − V4 −0.052 to +0.069. Brier score 0.184 against 0.177 for the base rate
  (calibration slope 0.53): the class-balanced probabilities are not usable as probabilities.
- **Web app (registered rule):** last round's model (V4_ensemble) stays the default; the
  revision 7 model is offered beside it, with a note.

**Exploratory, after the test** (`scripts/active_fire/camp_exploratory.py`,
`reports/active_fire/camp_exploratory.json`): the registered mean gives every issue time the
same weight, and 15 of the 27 come after 7 p.m. on the first day, when only 10–18 destroyed
homes were still ahead of the fire; there both models beat distance (about 0.85–0.93 against
0.70–0.75). In the first two issue times (07:00 and 08:00), 25,318 homes were ahead and 13,861
of them were about to be destroyed: V7 0.501, V4 0.538, distance 0.758. Distance led until
6 p.m. At 07:00 both models follow static inputs (Spearman with slope over 100 m 0.80,
wildland fuel 100–300 m 0.77, buildings within 300 m −0.67): they rank isolated homes in steep
brush first, the pattern of the smaller fires in training, while the dense town burned
(buildings within 300 m alone 0.72, gust 0.75). The fire-based inputs barely vary that early.
On the development fires the same hours were weak for every method on Palisades and Eaton
(destruction-weighted 0.61–0.70), and distance was inverted on Woolsey (0.30).

Consequence for the next round (not registered): select and test on what a warning needs,
the destruction-weighted AUC or the first hours, rather than the mean over issue times; give
large urban fires more than an equal share of the training weight (Camp can join the
development set); and do not let static rural priors override proximity when the fire-based
inputs carry little information.

## D050: Pilots for a next round find no robust fix; no revision 8 registered

Exploratory, after the Camp test, on the 12 development fires (the 11 plus Camp, whose test
is complete), all homes in the area, leave-one-fire-out. Selection rule fixed before the
first pilot: the highest mean over fires of the destruction-weighted AUC, among variants whose
plain mean AUC is within 0.01 of revision 7's.

Pilot 1 (`scripts/active_fire/v8_pilot.py`, `emberestimate.active_fire.v8`): revision 7's
ensemble with other training weights or without the static inputs.

| Variant | Mean AUC | Destruction-weighted | Four big fires, weighted |
|---|---|---|---|
| Revision 7 (classes balanced, fires equal) | 0.847 | **0.799** | 0.664 |
| Revision 4 (W0_V4) | 0.812 | 0.774 | 0.658 |
| Fires weighted by √destroyed / by destroyed | 0.826 / 0.771 | 0.780 / 0.722 | 0.625 / 0.580 |
| Hours weighted by destroyed homes ahead, fires equal | 0.846 | 0.792 | 0.630 |
| Same, fires by √destroyed / by destroyed | 0.803 / 0.732 | 0.753 / 0.680 | 0.588 / 0.526 |
| No static inputs (fires equal) | 0.687 | 0.648 | 0.570 |
| Revision 7 averaged with distance | 0.828 | 0.779 | 0.645 |
| Distance only | 0.732 | 0.694 | 0.574 |

Pilot 2 (`scripts/active_fire/v8_wind_distance.py`): an unfitted wind-stretched distance
(the fire-spread ellipse, d (1 − e cos θ)/(1 − e), e from Anderson's length-to-breadth ratio
with wind) scores 0.712 weighted against 0.694 for plain distance (big fires 0.612 against
0.574): better on Woolsey, Palisades and Mountain, worse on Eaton, Borel and Fairview. Averaged
2:1 with revision 7's model it reaches 0.803 against 0.799 (big fires 0.675 against 0.664).

Decision: no variant earns a new test fire. The best blend's +0.004 is below the ≈0.005 jitter
seen between two fits of the same models (D048) and was picked after the fact; every change
trades one large fire for another (helping Camp and Palisades hurts Woolsey and Eaton).
Weighting towards the large fires makes even the large fires worse, and the static inputs
carry much of the skill on most fires. With four large urban fires, each leave-one-out fold
learns from three that disagree with each other (Woolsey's losses were far downwind, Camp's
nearest the fire, Palisades' and Eaton's weak for every method). The next improvement needs new
information rather than reweighting: more large urban fires (GOES-16 fire detections exist for
the Tubbs Fire night, 9 October 2017, about 330 MB), better spread physics (spotting, fuel
continuity through neighbourhoods) or other real-time inputs. More fires would push the
download ledger (8.37 GB) past the 10 GB rule, which needs the user's approval.
