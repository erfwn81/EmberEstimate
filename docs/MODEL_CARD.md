# Model card — development status

Scientific model status: **no real-data classifier trained or released**. Tiny generated-data
checkpoints exist locally for software smoke tests only; they are not damage-assessment models.
No LA benchmark accuracy, real calibration result or deployment recommendation exists.

Intended research: visible wildfire building-damage classification from paired high-resolution
imagery, with NASA auxiliary context, explicit structure type and review flags. Intended first
events: Eaton and Palisades, January 2025. See RESPONSIBLE_USE.md for excluded uses.

Before release, record architecture, parameter count, weight license/provenance, training data
and event split, source/crosswalk versions, image dates/GSD, structure-type coverage, hardware,
configuration/seed, measured predictive/calibration/severe-damage metrics, efficiency, limitations,
failure cases and review-threshold behavior. Include geographic domain limits and data rights.

Structural-loss estimates need a separate documented cost source/year and damage-ratio model.
Neither a damage probability nor an assumed loss range establishes engineering safety or a
verified insurance/repair outcome.

## Implemented research software

ResNet-18, EfficientNet-B0, MobileNetV3-small and a tiny test encoder; pre/post/difference/
shared-paired input modes; optional masks, context/missingness and structure embeddings.
Training infrastructure supports deterministic seeds, AMP, weighting/focal/sampling, AdamW,
early stopping, validation selection, local checkpoints and test-isolated evaluation.

Real training/evaluation events: none. Eligible real classifier examples: zero. Default
synthetic smoke splits: 40/15/15 generated train/validation/test examples. No pretrained
weights were used. Smoke accuracy/F1/calibration values are debugging outputs and convey
no wildfire skill. No learned weights are published. Architecture timing uses random
weights, not the smoke checkpoints; exact costs are in EFFICIENCY_REPORT.md.

Intended use is method development and expert review under source rights. Geographic targets
remain Eaton/Palisades, but no operational geography is validated. No class/type/event subgroup
performance or fairness claim exists. Hidden interior damage, timing/source differences,
alignment, ambiguous structures, selected neighborhoods and imbalance are known risks.
Temperature scaling/reliability/Brier/ECE/entropy/review rules are implemented; no calibrated
LA probabilities or validated OOD detector exists. Environmental cost is not measured.

Prohibited: automatic insurance denial, final claim settlement, final engineering decisions,
owner profiling, geographic deployment without validation, or interpreting no visible damage
as proof of no damage. Human review is mandatory for uncertain/unsupported assessments.
