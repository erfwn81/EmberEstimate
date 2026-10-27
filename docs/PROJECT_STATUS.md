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

## Phase 1

In progress: official metadata and source/license review. The first milestone is **not yet met**.
No reviewed building chain or training data exists. Do not count catalog availability as a
successful spatial or temporal match.

## Continuation contract

Read this file and inspect Git status at the start of every phase. State objective, expected
files, data/license/storage risks. At phase end, test, update this file and decisions, record
blockers, commit coherent work and give the next command. Keep unsuccessful access attempts
visible. Never silently pass a data-access or licensing blocker.

Next: finish Phase 1 feasibility report and sample evidence before starting Phase 2.
