# Project status

Updated: 2026-10-26 (America/Los_Angeles).

## Authorized scope

Execute Phase 0 and Phase 1 only; do not train a model. User authorized pushing to
https://github.com/erfwn81/EmberEstimate.git. Keep the separate WRF-SFIRE repository untouched.
An active Codex goal tracks this first milestone. Subsequent phases remain gated.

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

DINS redistribution/derived-output permissions unresolved; Maxar is noncommercial. No dataset,
photos or weights may be published on the strength of public access alone. Registration residuals
are unmeasured, 12 label points lack containing footprints, accessory cases need review, and
the visual sample is heavily selected. NOAA tile date/GSD, NASA granules, xBD release terms,
NSI cost vintage and assessor terms need further selection/verification. GPU driver/VRAM/CUDA
remain unverified. These limitations prevent a full training dataset or operational claims.

Git delivery: Phase 0 commit `59fa684` and Phase 1 code commit `ece9ec2` pushed successfully
to origin/main. A final documentation-only handoff commit records this verified result; its
message skips redundant CI. User authorized pushing. No datasets or imagery were published.

## Continuation contract

Read this file and inspect Git status at the start of every phase. State objective, expected
files, data/license/storage risks. At phase end, test, update this file and decisions, record
blockers, commit coherent work and give the next command. Keep unsuccessful access attempts
visible. Never silently pass a data-access or licensing blocker.

Next phase (requires extending the brief's current Phase 0/1 scope): Phase 2 pilot data pipeline,
starting with registration QC, broader type/class coverage and source-use decisions. Do not
train yet. Exact immediate local check: `.venv/bin/python -m emberestimate doctor`.
