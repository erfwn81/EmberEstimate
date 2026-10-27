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
