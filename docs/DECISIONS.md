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
