# Controlled comparison status

No eligible real training/test corpus is available; every scientific result below is
**not yet measured**. Configuration availability is not an experiment result.

| Comparison | Configuration / implementation | Real result |
|---|---|---|
| Post-only | configs/train/post_only_resnet18.yaml | not yet measured |
| Pre-only | configs/train/pre_only_resnet18.yaml | not yet measured |
| Absolute difference | configs/train/difference_resnet18.yaml; six-statistic logistic baseline | not yet measured |
| Paired/shared ResNet | configs/train/siamese_resnet18.yaml | not yet measured |
| Paired + footprint mask | configs/train/siamese_mask.yaml | not yet measured |
| Paired + NASA/context | configs/train/siamese_context.yaml; date/rights/nonempty-feature gate | not yet measured |

Future comparisons must use identical accepted rows, event splits, image resolution, backbone,
metrics and model-selection rules. The NASA-context configuration is generic feature plumbing,
not proof of permitted/scientifically valid radar use. Missing optional features have explicit
presence indicators. Structure embeddings require a frozen training vocabulary. DINS5 and
xBD JDS4 are separate tasks; no automatic cross-source class pooling.

CE, class weighting, focal loss and balanced sampling are implemented. Weighting plus sampling
is refused without a separately registered comparison. Registration/context-padding experiments
need rebuilt, QC-verified crops; do not toggle a flag and assume data equivalence. No large LA
hyperparameter search, subgroup claim or confidence interval is reported. Cluster-bootstrap
support returns an explicit unavailable result with fewer than five independent groups.

Generated-data model/metric/calibration checks and the synthetic misclassification gallery
are debugging artifacts only. There are zero scientific ablation rows, event-specific LA
performance rows and damage/structure subgroup accuracy results.
