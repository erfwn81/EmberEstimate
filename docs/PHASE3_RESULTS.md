# Phase 3 results: binary destroyed vs not (round 1, seed 17)

Dataset `emberestimate-palisades-v0.3` (`uniform_naip`: NAIP 2024 pre, Maxar post), trained on
train tier_A + tier_B (5,469 buildings), model selection and temperature scaling on validation
(1,130) only, each final model evaluated **once** per test set. Splits are 937.5 m imagery
blocks (D024); 95% CIs resample blocks (1,000 bootstrap draws). Labels are DINS strings mapped
to destroyed = 1, otherwise 0; nothing was relabelled from imagery. One seed only: differences
smaller than the CIs are not evidence. Research use only; not an operational assessment.

Settings: ImageNet weights, 224 px at 0.305 m, mask as a 4th input channel, train-only
augmentation (shared flips/90° rotations, independent colour jitter, ±10 px pre-vs-post shift),
inverse-sqrt class-weighted cross-entropy, AdamW 3e-4 / 1e-4, cosine, ≤ 30 epochs, early stop
on validation macro-F1 (patience 5), batch 64, AMP, RTX 4070, RAM capped at 12 GB.

### Spatial test (NAIP pre) — n = 2668 buildings in 46 blocks (CIs resample blocks)

| model | seed | macro-F1 [95% CI] | balanced acc. [CI] | destroyed recall [CI] | destroyed precision | AUROC [CI] | ECE | Brier | T | best epoch | train min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| majority | 17 | 0.264 [0.173, 0.352] | 0.500 [0.500, 0.500] | 1.000 [1.000, 1.000] | 0.359 | 0.500 [0.500, 0.500] | 0.631 | 1.256 | 1.0 | – | 0.0 |
| stratified | 17 | 0.490 [0.428, 0.524] | 0.518 [0.490, 0.532] | 0.613 [0.556, 0.638] | 0.373 | 0.518 [0.490, 0.532] | 0.499 | 0.998 | 1.0 | – | 0.0 |
| post_only_resnet18 | 17 | 0.980 [0.967, 0.986] | 0.980 [0.968, 0.987] | 0.974 [0.948, 0.985] | 0.976 | 0.997 [0.994, 0.998] | 0.004 | 0.027 | 1.2765 | 10 | 4.6 |
| difference_resnet18 | 17 | 0.978 [0.964, 0.983] | 0.979 [0.966, 0.984] | 0.978 [0.952, 0.988] | 0.965 | 0.997 [0.993, 0.998] | 0.005 | 0.034 | 1.0964 | 7 | 3.6 |
| siamese_resnet18 | 17 | 0.818 [0.747, 0.861] | 0.858 [0.827, 0.884] | 0.993 [0.977, 0.998] | 0.668 | 0.991 [0.979, 0.995] | 0.031 | 0.264 | 3.194 | 2 | 2.4 |
| siamese_resnet18_dbn | 17 | 0.984 [0.972, 0.988] | 0.983 [0.971, 0.987] | 0.974 [0.952, 0.982] | 0.984 | 0.997 [0.994, 0.998] | 0.005 | 0.024 | 1.3107 | 6 | 3.8 |

### Western-edge test (Maxar pre) — n = 1460 buildings in 30 blocks (CIs resample blocks)

| model | seed | macro-F1 [95% CI] | balanced acc. [CI] | destroyed recall [CI] | destroyed precision | AUROC [CI] | ECE | Brier | T | best epoch | train min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| majority | 17 | 0.167 [0.115, 0.209] | 0.500 [0.500, 0.500] | 1.000 [1.000, 1.000] | 0.201 | 0.500 [0.500, 0.500] | 0.789 | 1.567 | 1.0 | – | 0.0 |
| stratified | 17 | 0.421 [0.370, 0.462] | 0.500 [0.466, 0.523] | 0.587 [0.531, 0.625] | 0.200 | 0.500 [0.466, 0.523] | 0.543 | 1.084 | 1.0 | – | 0.0 |
| post_only_resnet18 | 17 | 0.975 [0.959, 0.988] | 0.970 [0.953, 0.985] | 0.945 [0.914, 0.974] | 0.975 | 0.996 [0.991, 0.998] | 0.004 | 0.026 | 1.2765 | 10 | 4.6 |
| difference_resnet18 | 17 | 0.674 [0.560, 0.775] | 0.809 [0.726, 0.870] | 0.980 [0.945, 0.996] | 0.404 | 0.958 [0.918, 0.978] | 0.164 | 0.447 | 1.0964 | 7 | 3.6 |
| siamese_resnet18 | 17 | 0.786 [0.729, 0.822] | 0.882 [0.848, 0.907] | 0.976 [0.945, 0.991] | 0.537 | 0.986 [0.966, 0.994] | 0.054 | 0.267 | 3.194 | 2 | 2.4 |
| siamese_resnet18_dbn | 17 | 0.963 [0.941, 0.976] | 0.944 [0.914, 0.962] | 0.887 [0.829, 0.924] | 1.000 | 0.995 [0.991, 0.998] | 0.010 | 0.040 | 1.3107 | 6 | 3.8 |

Confusion matrices, spatial test (rows true not/destroyed, columns predicted):
post-only [[1687, 23], [25, 933]]; difference [[1676, 34], [21, 937]];
Siamese (shared BN) [[1237, 473], [7, 951]]; Siamese domain-BN [[1695, 15], [25, 933]].

Training time and memory (seed 17): post-only 4.6 min (15 epochs, best 10, peak 1.1 GB VRAM,
11.18 M parameters); difference 3.6 min (12 epochs, best 7, 1.1 GB); Siamese shared-BN 2.4 min
(7, best 2, 1.8 GB); Siamese domain-BN 3.8 min (11 epochs, best 6, 1.8 GB, 11.19 M). Data
loading (npz decode) rather than the GPU limits throughput.

## Siamese BatchNorm defect and fix (decided on validation only)

The first Siamese run (`siamese_resnet18`, shared encoder as specified) trained normally
(training loss 0.048) but its validation macro-F1 oscillated 0.67–0.80 and it stopped at
epoch 7. Cause: one set of BatchNorm running statistics was shared by NAIP pre and Maxar post
images; in training each call is normalised with its own batch statistics, at evaluation with
the mixed running statistics. Evaluating the same checkpoint on **validation** with per-domain
batch statistics raised validation macro-F1 from 0.804 to 0.966. The fix
(`siamese_resnet18_dbn`) keeps all convolution and linear weights shared and gives pre and
post their own BatchNorm layers (+9,600 parameters over the shared-BN Siamese). Both runs are reported; the defect run
is not a measure of paired models.

## Leakage check (any model > 0.97 macro-F1)

Post-only exceeded 0.97, so before reporting: no test footprint intersects a train footprint;
no identical post crop appears in train and test; no test block contains train buildings
(block-id model test AUC 0.500); model-visible acquisition metadata AUC 0.516. 82 test crops
partly overlap a train crop's image area (centroids ≥ 33 m apart; the 50 m buffer is on DINS
points) and 6 merged footprints are shared by val and test; excluding those 89 records leaves
post-only macro-F1 at 0.981 (they score 0.955), so they do not inflate the result. A
hand-crafted post-mask colour-statistics logistic model reaches only 0.718 macro-F1, so the
score reflects learned rubble/roof appearance rather than a trivial cue. Binary
destroyed-vs-rest from 0.3 m post imagery with a footprint mask is an easy discrimination;
affected/minor/major are only 10% of test and are counted as "not destroyed".

## Conclusions

- **Paired does not beat post-only beyond the CI overlap.** Spatial test: Siamese domain-BN
  0.984 [0.972, 0.988] vs post-only 0.980 [0.967, 0.986] macro-F1; destroyed recall identical
  (0.974). Difference 0.978 [0.964, 0.983].
- **Post-only transfers best to a different pre source.** On the western edge with Maxar pre,
  post-only (which ignores pre) holds 0.975; Siamese domain-BN drops to 0.963 with destroyed
  recall 0.887 [0.829, 0.924] vs 0.945; the difference model collapses to 0.674 (it learned
  NAIP-specific differences). A paired model trained on NAIP pre is sensitive to pre sensor.
- Calibration after temperature scaling is good for the three working models (ECE ≤ 0.01).
- Errors are few (post-only 48 of 2,668; Siamese domain-BN 40; 28 shared) and largely data
  limited rather than model limited (see below).

## Error analysis (post-only, spatial test; 10 worst of each)

Galleries: `outputs/phase3/errors/post_only_resnet18-binary-s17_spatial_{fn,fp}.png` (local,
ignored).

- False negatives (25 total; labelled Destroyed, predicted not): in 7 of 10 the post image
  shows an intact roof inside the footprint with rubble immediately beside it — the DINS point
  most likely matched a surviving neighbouring structure (wrong building/association) or the
  label is wrong; 1 occluded by trees/burned vegetation; 1 standing roof with damage not
  visible from above; 1 footprint offset onto a neighbour.
- False positives (23 total): 4 label/visibility mismatches (labelled Minor or No Damage but
  collapsed in the post image); 3 partial damage at the Major/destroyed boundary or partly
  burned large buildings; 2 occluded under burned canopy; 1 beachfront lot between destroyed
  neighbours.

Not yet run (by instruction): 3-class, seeds 23/42, EfficientNet-B0/MobileNetV3, GE01-post
variant, ablations, Eaton cross-event test.
