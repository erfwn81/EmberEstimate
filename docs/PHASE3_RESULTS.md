# Phase 3 results — Palisades building damage at scale, Eaton cross-event test

Final results document (2026-11-05). The summary below is followed by the round-by-round
record (rounds 1–5), which holds every table, intervals and figure path. Research use only:
scores measure agreement with CAL FIRE DINS inspection labels on two January 2025 fires.

## Summary

**Data.** `emberestimate-palisades-v0.3`: all 12,081 Palisades DINS records with ORNL/FEMA
(+ Microsoft fallback) footprints, NAIP 2024 pre and Maxar January 2025 post imagery, 224 px
crops at 0.305 m, automated QC tiers (D022–D024) and 937.5 m imagery-block splits with the
Maxar-pre zone held out as test and a 50 m buffer. Train / val / test (tier_A + tier_B): 5,469
/ 1,130 / 2,668 buildings; western-edge Maxar-pre test 1,460. `emberestimate-eaton-v0.1`: all
18,428 Eaton records through the identical pipeline, 11,798 scored (cross-event only). Gates
G1 (class support), G2 (contact-sheet error ≤ 10%), G3 (no metadata or location leakage) and
G4 (validation, tests) pass for Palisades and, where applicable, Eaton (PHASE3_COUNTS.md).
Downloads total about 3.7 GB.

**Binary (destroyed vs not), 3 seeds, mean [95% block CI of the seed mean].**

| model | Palisades spatial test | Palisades western edge (Maxar pre) | Eaton zero-shot, NAIP pre | Eaton zero-shot, Maxar pre |
|---|---|---|---|---|
| post-only ResNet-18 | 0.982 [0.971, 0.987] | 0.977 [0.962, 0.984] | 0.976 [0.972, 0.980] | 0.982 [0.977, 0.986] |
| Siamese ResNet-18 (separate BN) | 0.982 [0.968, 0.987] | 0.971 [0.956, 0.981] | 0.981 [0.975, 0.985] | 0.980 [0.974, 0.984] |
| difference ResNet-18 | 0.977 [0.962, 0.982] | 0.769 [0.691, 0.835] | 0.973 [0.968, 0.976] | 0.900 [0.873, 0.917] |
| post-only ResNet-18, no mask (released configuration, 3-seed mean) | 0.984 [0.973, 0.988] | 0.977 [0.960, 0.987] | 0.981 [0.975, 0.985] | 0.988 [0.984, 0.991] |
| majority / stratified baseline | 0.264 / 0.490 | 0.167 / 0.421 | – | – |

**Paired vs post-only:** Siamese minus post-only macro-F1, pooled over seeds on the same
resampled blocks: −0.0003 [−0.0052, +0.0032] (spatial) and −0.0056 [−0.0118, +0.0027]
(western edge). **Paired inputs give no detectable gain**, and models that depend on the pre
image lose more when the pre sensor changes.

**3-class:** macro-F1 0.740 (post-only) / 0.736 (Siamese) on the spatial test; per-class
recall no_damage 0.93 / 0.91, **damaged 0.31 / 0.33**, destroyed 0.97 / 0.97. Eaton zero-shot
0.73–0.77.

**Efficiency:** all six backbone/mode combinations are within 0.003 macro-F1. ResNet-18
post-only: 0.85 ms GPU batch-1; MobileNetV3-small: 17.7k crops/s at batch 64 and 1.9 ms on
CPU with 0.93 M parameters. End-to-end `predict`: 266 buildings/s on the RTX 4070.

**Cross-event:** Palisades models transfer to Eaton without loss. Scores above 0.99 (Siamese
EfficientNet-B0 on Eaton Maxar-pre) were checked for leakage and are explained by the
near-nadir WV03 post image (every model ≈ 0.99 there, ≈ 0.97 on GE01-post buildings).

**Ablations:** mask, focal loss, shift jitter and tier_A-only training each move macro-F1
within the intervals; tier_A-only (half the data) is at least as good. The GE01-post variant is
higher on validation but transfers worse to Maxar-pre buildings.

**Label audit:** 33 unique buildings where all six post-only/Siamese runs confidently disagree
with DINS: 19 DINS point on a neighbouring structure, 11 label likely wrong, 2 footprint
offset, 1 model error. Removing them changes macro-F1 by +0.001–0.003 (circular upper bound).

**Decisions:** D021 (source pairing), D022 (crop/tier pipeline), D023/D023a (coarse alignment
gates tiers; fine registration diagnostic), D024 (exclusions, block splits, redefined G3),
D025 (final models: binary `post_only_resnet18_nomask` s42, 3-class `post_only_resnet18` s17,
chosen on validation only), D026 (Eaton sources). Protocol revision 2 registers the design.

---

# Round 1: binary destroyed vs not (seed 17)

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

# Round 2: full Palisades grid (2026-11-05)

45 new training runs (seeds 23/42 for the round-1 models; seeds 17/23/42 otherwise), all on
`emberestimate-palisades-v0.3`, protocol revision 2. Every paired model uses separate
BatchNorm for pre and post (`_dbn`); the shared-BatchNorm Siamese is the single-seed defect
ablation from round 1. Selection and temperature on validation only; each test set scored
once per run. "mean ± sd" is over the three seeds; brackets are the 95% block-bootstrap
interval of the **seed-averaged** metric (1,000 draws of the 46 test blocks; 30 for the western
edge, which uses Maxar pre-fire imagery the models never saw in training). No result exceeds
0.99 macro-F1. Generated by `scripts/report_phase3_r2.py`; per-run rows in
`reports/experiments/phase3_results.csv` (local).

### Main binary models, 3 seeds

| model | val macro-F1 (mean ± sd) | test set | n / blocks | macro-F1 mean ± sd [block CI of seed mean] | destroyed recall | destroyed precision | balanced acc. |
|---|---|---|---|---|---|---|---|
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.971, 0.987] | 0.977 ± 0.008 [0.955, 0.985] | 0.978 | 0.982 |
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.002 [0.962, 0.984] | 0.949 ± 0.016 [0.917, 0.968] | 0.977 | 0.972 |
| difference_resnet18 | 0.9771 ± 0.0030 (n=3) | spatial test | 2668 / 46 | 0.977 ± 0.003 [0.962, 0.982] | 0.975 ± 0.004 [0.946, 0.986] | 0.966 | 0.978 |
| difference_resnet18 | 0.9771 ± 0.0030 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.769 ± 0.093 [0.691, 0.835] | 0.962 ± 0.013 [0.917, 0.983] | 0.542 | 0.863 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.968, 0.987] | 0.973 ± 0.001 [0.941, 0.985] | 0.981 | 0.981 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.971 ± 0.006 [0.956, 0.981] | 0.917 ± 0.023 [0.877, 0.945] | 0.993 | 0.958 |

### Paired (Siamese domain-BN) minus post-only, macro-F1

| test set | seed | difference | 95% CI (shared block draws) |
|---|---|---|---|
| spatial test | 17 | +0.0032 | [-0.0013, +0.0101] |
| spatial test | 23 | -0.0020 | [-0.0130, +0.0042] |
| spatial test | 42 | -0.0021 | [-0.0113, +0.0061] |
| spatial test | pooled | -0.0003 | [-0.0052, +0.0032] |
| western edge (Maxar pre) | 17 | -0.0120 | [-0.0258, +0.0004] |
| western edge (Maxar pre) | 23 | -0.0034 | [-0.0134, +0.0043] |
| western edge (Maxar pre) | 42 | -0.0015 | [-0.0127, +0.0188] |
| western edge (Maxar pre) | pooled | -0.0056 | [-0.0118, +0.0027] |

- spatial test: pooled -0.0003 [-0.0052, +0.0032] → no detectable difference (CI includes 0).
- western edge (Maxar pre): pooled -0.0056 [-0.0118, +0.0027] → no detectable difference (CI includes 0).

Verdict: **paired does not beat post-only.** Pooled over seeds the Siamese minus post-only
macro-F1 difference is −0.0003 [−0.0052, +0.0032] on the spatial test and −0.0056
[−0.0118, +0.0027] on the western edge (same resampled blocks for both models); both
intervals contain zero. On the western edge the Siamese loses destroyed recall (0.917 vs
0.949), and the difference model fails to transfer (0.769 ± 0.093).

Calibration after validation temperature scaling (mean over seeds, spatial / western edge):
ECE post-only 0.005 / 0.007, Siamese 0.006 / 0.009, difference 0.007 / 0.098; Brier 0.027 /
0.025, 0.026 / 0.032, 0.037 / 0.290. Reliability diagram:
`reports/figures/phase3/reliability_binary_spatial.png`.

### 3-class models, 3 seeds

| model | val macro-F1 (mean ± sd) | test set | n / blocks | macro-F1 mean ± sd [block CI of seed mean] | destroyed recall | destroyed precision | balanced acc. |
|---|---|---|---|---|---|---|---|
| post_only_resnet18 | 0.7909 ± 0.0147 (n=3) | spatial test | 2668 / 46 | 0.740 ± 0.004 [0.715, 0.760] | 0.969 ± 0.007 [0.934, 0.983] | 0.979 | 0.736 |
| post_only_resnet18 | 0.7909 ± 0.0147 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.730 ± 0.015 [0.696, 0.749] | 0.928 ± 0.015 [0.896, 0.959] | 0.968 | 0.724 |
| siamese_resnet18_dbn | 0.7846 ± 0.0125 (n=3) | spatial test | 2668 / 46 | 0.736 ± 0.011 [0.713, 0.752] | 0.970 ± 0.001 [0.939, 0.982] | 0.987 | 0.739 |
| siamese_resnet18_dbn | 0.7846 ± 0.0125 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.713 ± 0.023 [0.672, 0.738] | 0.887 ± 0.030 [0.827, 0.926] | 0.995 | 0.700 |

| model | test set | class | support | precision (mean ± sd) | recall (mean ± sd) |
|---|---|---|---|---|---|
| post_only_resnet18 | spatial test | no_damage | 1513 | 0.910 ± 0.008 | 0.931 ± 0.027 |
| post_only_resnet18 | spatial test | damaged | 197 | 0.369 ± 0.048 | 0.308 ± 0.062 |
| post_only_resnet18 | spatial test | destroyed | 958 | 0.979 ± 0.006 | 0.969 ± 0.007 |
| post_only_resnet18 | western edge (Maxar pre) | no_damage | 1052 | 0.922 ± 0.010 | 0.945 ± 0.026 |
| post_only_resnet18 | western edge (Maxar pre) | damaged | 115 | 0.349 ± 0.025 | 0.299 ± 0.097 |
| post_only_resnet18 | western edge (Maxar pre) | destroyed | 293 | 0.968 ± 0.020 | 0.928 ± 0.015 |
| siamese_resnet18_dbn | spatial test | no_damage | 1513 | 0.908 ± 0.013 | 0.914 ± 0.038 |
| siamese_resnet18_dbn | spatial test | damaged | 197 | 0.343 ± 0.050 | 0.333 ± 0.107 |
| siamese_resnet18_dbn | spatial test | destroyed | 958 | 0.987 ± 0.005 | 0.970 ± 0.001 |
| siamese_resnet18_dbn | western edge (Maxar pre) | no_damage | 1052 | 0.905 ± 0.015 | 0.958 ± 0.037 |
| siamese_resnet18_dbn | western edge (Maxar pre) | damaged | 115 | 0.414 ± 0.091 | 0.255 ± 0.146 |
| siamese_resnet18_dbn | western edge (Maxar pre) | destroyed | 293 | 0.995 ± 0.005 | 0.887 ± 0.030 |

Confusion, post_only_resnet18 3-class spatial test, 3 seeds summed (rows DINS no_damage/damaged/destroyed): [[4225, 275, 39], [387, 182, 22], [33, 57, 2784]]
Confusion, siamese_resnet18_dbn 3-class spatial test, 3 seeds summed (rows DINS no_damage/damaged/destroyed): [[4150, 373, 16], [374, 197, 20], [50, 37, 2787]]

The damaged class (Affected + Minor + Major, 197 spatial-test buildings) is not separable
from no_damage at this resolution: recall 0.31 ± 0.06 (post-only) and 0.33 ± 0.11 (Siamese),
precision ≈ 0.35. Destroyed stays at 0.97 recall. 3-class ECE is 0.03–0.07. Confusion matrix
figures: `reports/figures/phase3/confusion_*_3class.png`.

### Backbones, binary, 3 seeds

| model | val macro-F1 (mean ± sd) | test set | n / blocks | macro-F1 mean ± sd [block CI of seed mean] | destroyed recall | destroyed precision | balanced acc. |
|---|---|---|---|---|---|---|---|
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.971, 0.987] | 0.977 ± 0.008 [0.955, 0.985] | 0.978 | 0.982 |
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.002 [0.962, 0.984] | 0.949 ± 0.016 [0.917, 0.968] | 0.977 | 0.972 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.968, 0.987] | 0.973 ± 0.001 [0.941, 0.985] | 0.981 | 0.981 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.971 ± 0.006 [0.956, 0.981] | 0.917 ± 0.023 [0.877, 0.945] | 0.993 | 0.958 |
| post_only_efficientnet_b0 | 0.9798 ± 0.0023 (n=3) | spatial test | 2668 / 46 | 0.985 ± 0.001 [0.975, 0.989] | 0.975 ± 0.000 [0.951, 0.986] | 0.985 | 0.984 |
| post_only_efficientnet_b0 | 0.9798 ± 0.0023 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.976 ± 0.003 [0.960, 0.986] | 0.940 ± 0.002 [0.903, 0.969] | 0.985 | 0.968 |
| siamese_efficientnet_b0_dbn | 0.9833 ± 0.0016 (n=3) | spatial test | 2668 / 46 | 0.984 ± 0.002 [0.974, 0.988] | 0.979 ± 0.002 [0.957, 0.988] | 0.980 | 0.984 |
| siamese_efficientnet_b0_dbn | 0.9833 ± 0.0016 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.002 [0.962, 0.988] | 0.939 ± 0.003 [0.900, 0.971] | 0.989 | 0.968 |
| post_only_mobilenet_v3_small | 0.9810 ± 0.0026 (n=3) | spatial test | 2668 / 46 | 0.984 ± 0.001 [0.973, 0.988] | 0.980 ± 0.002 [0.961, 0.989] | 0.978 | 0.984 |
| post_only_mobilenet_v3_small | 0.9810 ± 0.0026 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.976 ± 0.006 [0.960, 0.986] | 0.956 ± 0.010 [0.919, 0.977] | 0.969 | 0.974 |
| siamese_mobilenet_v3_small_dbn | 0.9801 ± 0.0024 (n=3) | spatial test | 2668 / 46 | 0.985 ± 0.002 [0.975, 0.989] | 0.976 ± 0.003 [0.950, 0.987] | 0.985 | 0.984 |
| siamese_mobilenet_v3_small_dbn | 0.9801 ± 0.0024 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.976 ± 0.002 [0.963, 0.985] | 0.933 ± 0.006 [0.900, 0.959] | 0.990 | 0.965 |

| model | params (M) | GPU batch-1 ms (median, p10–p90) | GPU batch-64 ms | throughput img/s (b64) | peak VRAM MB (b64) | CPU batch-1 ms | spatial macro-F1 |
|---|---|---|---|---|---|---|---|
| post_only_resnet18 | 11.18 | 0.85 (0.81–0.89) | 10.8 | 5932 | 849 | 9.0 | 0.9823 ± 0.0017 |
| siamese_resnet18_dbn | 11.19 | 1.47 (1.44–1.53) | 20.6 | 3103 | 454 | 17.7 | 0.9821 ± 0.0015 |
| post_only_efficientnet_b0 | 4.01 | 2.47 (2.39–2.55) | 14.7 | 4366 | 746 | 5.8 | 0.9846 ± 0.0013 |
| siamese_efficientnet_b0_dbn | 4.06 | 4.32 (4.24–4.41) | 28.3 | 2260 | 488 | 11.7 | 0.9841 ± 0.0020 |
| post_only_mobilenet_v3_small | 0.93 | 1.62 (1.59–1.69) | 3.6 | 17687 | 663 | 1.9 | 0.9836 ± 0.0011 |
| siamese_mobilenet_v3_small_dbn | 0.94 | 2.83 (2.73–2.90) | 5.8 | 11081 | 212 | 3.8 | 0.9848 ± 0.0023 |
| difference_resnet18 | 11.18 | 0.85 (0.83–0.88) | 10.8 | 5907 | 468 | 8.9 | – |

All six backbone/mode combinations are within 0.003 macro-F1 on the spatial test and within
each other's intervals. ResNet-18 post-only has the lowest GPU batch-1 latency (0.85 ms);
MobileNetV3-small has the highest batch-64 throughput (17.7k crops/s) and the lowest CPU
latency (1.9 ms) with 0.93 M parameters. Data loading and preprocessing cost 1.6 ms per
building, more than any model's GPU inference. Figure:
`reports/figures/phase3/accuracy_vs_latency_binary.png`.

### GE01-post variant vs main (WV03-first)

| model | val macro-F1 (mean ± sd) | test set | n / blocks | macro-F1 mean ± sd [block CI of seed mean] | destroyed recall | destroyed precision | balanced acc. |
|---|---|---|---|---|---|---|---|
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.971, 0.987] | 0.977 ± 0.008 [0.955, 0.985] | 0.978 | 0.982 |
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.002 [0.962, 0.984] | 0.949 ± 0.016 [0.917, 0.968] | 0.977 | 0.972 |
| post_only_resnet18_ge01 | 0.9879 ± 0.0012 (n=3) | spatial test (GE01 post) | 2668 / 46 | 0.987 ± 0.001 [0.978, 0.991] | 0.987 ± 0.003 [0.971, 0.993] | 0.981 | 0.988 |
| post_only_resnet18_ge01 | 0.9879 ± 0.0012 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.969 ± 0.005 [0.953, 0.980] | 0.928 ± 0.007 [0.896, 0.955] | 0.974 | 0.961 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.968, 0.987] | 0.973 ± 0.001 [0.941, 0.985] | 0.981 | 0.981 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.971 ± 0.006 [0.956, 0.981] | 0.917 ± 0.023 [0.877, 0.945] | 0.993 | 0.958 |
| siamese_resnet18_dbn_ge01 | 0.9882 ± 0.0008 (n=3) | spatial test (GE01 post) | 2668 / 46 | 0.988 ± 0.004 [0.980, 0.991] | 0.986 ± 0.003 [0.969, 0.993] | 0.984 | 0.988 |
| siamese_resnet18_dbn_ge01 | 0.9882 ± 0.0008 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.955 ± 0.015 [0.940, 0.967] | 0.876 ± 0.050 [0.835, 0.907] | 0.988 | 0.937 |

Note: GE01 rows use their own variant's spatial test crops (`spatial_test_ge01_post`, same buildings, GE01 post) and are listed in the CSV; the comparison above is made on validation macro-F1.

On validation the GE01-post variant is higher (post-only 0.9879 vs 0.9836; Siamese 0.9882 vs
0.9840). On its own spatial test it reaches 0.987–0.988, but it transfers worse to the
western edge (post-only 0.969, Siamese 0.955 with destroyed recall 0.876), where GE01 and
the Maxar-pre zone meet. The two variants differ in post imagery for about 92% of buildings
(GE01 0.48 m GSD at 24.9° off-nadir, 2025-01-16, vs WV03 0.34 m at 20.6°, 2025-01-15), so this
is a sensor/view comparison, not a pure model comparison. The main variant stays WV03-first; the GE01 variant
is reported, not used for selection (validation rows have different images).

### Ablations, binary, 3 seeds (one factor each)

| model | val macro-F1 (mean ± sd) | test set | n / blocks | macro-F1 mean ± sd [block CI of seed mean] | destroyed recall | destroyed precision | balanced acc. |
|---|---|---|---|---|---|---|---|
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.968, 0.987] | 0.973 ± 0.001 [0.941, 0.985] | 0.981 | 0.981 |
| siamese_resnet18_dbn | 0.9840 ± 0.0017 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.971 ± 0.006 [0.956, 0.981] | 0.917 ± 0.023 [0.877, 0.945] | 0.993 | 0.958 |
| siamese_resnet18_dbn_nomask | 0.9826 ± 0.0017 (n=3) | spatial test | 2668 / 46 | 0.979 ± 0.004 [0.963, 0.985] | 0.975 ± 0.001 [0.951, 0.985] | 0.972 | 0.980 |
| siamese_resnet18_dbn_nomask | 0.9826 ± 0.0017 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.965 ± 0.008 [0.946, 0.976] | 0.911 ± 0.032 [0.872, 0.938] | 0.980 | 0.953 |
| siamese_resnet18_dbn_tierA | 0.9882 ± 0.0013 (n=3) | spatial test | 2668 / 46 | 0.984 ± 0.004 [0.973, 0.988] | 0.981 ± 0.002 [0.960, 0.988] | 0.979 | 0.984 |
| siamese_resnet18_dbn_tierA | 0.9882 ± 0.0013 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.006 [0.963, 0.984] | 0.958 ± 0.003 [0.920, 0.976] | 0.969 | 0.975 |
| siamese_resnet18_dbn_focal | 0.9827 ± 0.0012 (n=3) | spatial test | 2668 / 46 | 0.979 ± 0.004 [0.964, 0.985] | 0.971 ± 0.008 [0.940, 0.985] | 0.976 | 0.979 |
| siamese_resnet18_dbn_focal | 0.9827 ± 0.0012 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.970 ± 0.005 [0.955, 0.980] | 0.922 ± 0.017 [0.888, 0.949] | 0.984 | 0.959 |
| siamese_resnet18_dbn_nojitter | 0.9811 ± 0.0018 (n=3) | spatial test | 2668 / 46 | 0.981 ± 0.003 [0.968, 0.986] | 0.976 ± 0.006 [0.952, 0.987] | 0.976 | 0.981 |
| siamese_resnet18_dbn_nojitter | 0.9811 ± 0.0018 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.968 ± 0.004 [0.952, 0.978] | 0.911 ± 0.020 [0.875, 0.941] | 0.988 | 0.954 |
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | spatial test | 2668 / 46 | 0.982 ± 0.002 [0.971, 0.987] | 0.977 ± 0.008 [0.955, 0.985] | 0.978 | 0.982 |
| post_only_resnet18 | 0.9836 ± 0.0032 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.002 [0.962, 0.984] | 0.949 ± 0.016 [0.917, 0.968] | 0.977 | 0.972 |
| post_only_resnet18_nomask | 0.9834 ± 0.0028 (n=3) | spatial test | 2668 / 46 | 0.984 ± 0.001 [0.973, 0.988] | 0.978 ± 0.001 [0.957, 0.987] | 0.981 | 0.984 |
| post_only_resnet18_nomask | 0.9834 ± 0.0028 (n=3) | western edge (Maxar pre) | 1460 / 30 | 0.977 ± 0.002 [0.960, 0.987] | 0.948 ± 0.002 [0.913, 0.973] | 0.979 | 0.971 |

No single factor moves spatial-test macro-F1 outside the intervals. Removing the mask costs the
Siamese 0.003 (spatial) and 0.006 (western edge), and costs post-only nothing; focal loss and
removing the ±10 px shift jitter are neutral to slightly worse. Training on tier_A only (2,810
buildings) scores at least as well as tier_A + tier_B (5,469) and has the best western-edge
destroyed recall (0.958), suggesting tier_B label/geometry noise rather than data volume
limits performance; its validation score is on tier_A rows only and is not comparable.

### Breakdown by structure type and tier (spatial test, 3-seed mean)

| model | field | group | n | destroyed | macro-F1 | destroyed recall |
|---|---|---|---|---|---|---|
| post_only_resnet18 | structure_type_normalized | residential_single_family | 2478 | 927 | 0.983 | 0.976 |
| post_only_resnet18 | structure_type_normalized | residential_multi_family | 152 | 30 | 0.980 | 1.000 |
| post_only_resnet18 | structure_type_normalized | commercial | 21 | 1 | 0.827 | 1.000 |
| post_only_resnet18 | structure_type_normalized | public_institutional | 16 | 0 | 0.989 | nan |
| post_only_resnet18 | structure_type_normalized | mixed_commercial_residential | 1 | 0 | 1.000 | nan |
| post_only_resnet18 | tier | tier_B | 2159 | 810 | 0.981 | 0.974 |
| post_only_resnet18 | tier | tier_A | 509 | 148 | 0.988 | 0.991 |
| siamese_resnet18_dbn | structure_type_normalized | residential_single_family | 2478 | 927 | 0.982 | 0.972 |
| siamese_resnet18_dbn | structure_type_normalized | residential_multi_family | 152 | 30 | 0.993 | 1.000 |
| siamese_resnet18_dbn | structure_type_normalized | commercial | 21 | 1 | 0.940 | 1.000 |
| siamese_resnet18_dbn | structure_type_normalized | public_institutional | 16 | 0 | 0.989 | nan |
| siamese_resnet18_dbn | structure_type_normalized | mixed_commercial_residential | 1 | 0 | 0.333 | nan |
| siamese_resnet18_dbn | tier | tier_B | 2159 | 810 | 0.981 | 0.970 |
| siamese_resnet18_dbn | tier | tier_A | 509 | 148 | 0.988 | 0.986 |

Structure-type groups other than single- and multi-family residences have 1–21 test buildings
and few destroyed examples; their scores are not interpretable. tier_A scores slightly higher
than tier_B (0.988 vs 0.981).

# Round 3: Eaton cross-event test (2026-11-05)

`emberestimate-eaton-v0.1` was built with the identical pipeline and rules (D022–D024, D026);
counts and gates are in PHASE3_COUNTS.md (G2 and G4 pass). Zero-shot means the frozen
Palisades checkpoints and their **Palisades validation temperatures**, with nothing refitted
or selected on Eaton. All 11,798 Eaton tier_A + tier_B records are scored (NAIP pre), and the
8,025 of them covered by the 2025-01-01 Maxar pre image are scored again with Maxar pre.
Intervals resample the 49 (42) Eaton blocks.

| model | task | Eaton variant | n / blocks | macro-F1 | destroyed recall | destroyed precision | ECE |
|---|---|---|---|---|---|---|---|
| post_only_resnet18 | binary | Eaton, NAIP pre | 11798 / 49 | 0.976 ± 0.005 [0.972, 0.980] | 0.977 ± 0.013 [0.964, 0.985] | 0.976 | 0.004 |
| post_only_resnet18 | binary | Eaton, Maxar pre | 8025 / 42 | 0.982 ± 0.006 [0.977, 0.986] | 0.987 ± 0.006 [0.976, 0.993] | 0.975 | 0.004 |
| siamese_resnet18_dbn | binary | Eaton, NAIP pre | 11798 / 49 | 0.981 ± 0.003 [0.975, 0.985] | 0.974 ± 0.008 [0.960, 0.982] | 0.987 | 0.010 |
| siamese_resnet18_dbn | binary | Eaton, Maxar pre | 8025 / 42 | 0.980 ± 0.006 [0.974, 0.984] | 0.962 ± 0.015 [0.941, 0.974] | 0.995 | 0.011 |
| difference_resnet18 | binary | Eaton, NAIP pre | 11798 / 49 | 0.973 ± 0.002 [0.968, 0.976] | 0.973 ± 0.003 [0.959, 0.980] | 0.972 | 0.009 |
| difference_resnet18 | binary | Eaton, Maxar pre | 8025 / 42 | 0.900 ± 0.050 [0.873, 0.917] | 0.979 ± 0.010 [0.966, 0.987] | 0.843 | 0.029 |
| siamese_efficientnet_b0_dbn | binary | Eaton, NAIP pre | 11798 / 49 | 0.987 ± 0.001 [0.983, 0.990] | 0.990 ± 0.003 [0.984, 0.993] | 0.984 | 0.010 |
| siamese_efficientnet_b0_dbn | binary | Eaton, Maxar pre | 8025 / 42 | 0.991 ± 0.001 [0.987, 0.994] | 0.986 ± 0.003 [0.977, 0.992] | 0.994 | 0.012 |
| post_only_resnet18_nomask | binary | Eaton, NAIP pre | 11798 / 49 | 0.981 ± 0.006 [0.975, 0.985] | 0.973 ± 0.013 [0.958, 0.982] | 0.988 | 0.007 |
| post_only_resnet18_nomask | binary | Eaton, Maxar pre | 8025 / 42 | 0.988 ± 0.001 [0.984, 0.991] | 0.983 ± 0.002 [0.969, 0.989] | 0.991 | 0.007 |
| post_only_resnet18 | 3class | Eaton, NAIP pre | 11798 / 49 | 0.760 ± 0.003 [0.743, 0.775] | 0.979 ± 0.011 [0.968, 0.986] | 0.983 | 0.045 |
| post_only_resnet18 | 3class | Eaton, Maxar pre | 8025 / 42 | 0.772 ± 0.003 [0.750, 0.790] | 0.987 ± 0.001 [0.978, 0.992] | 0.987 | 0.046 |
| siamese_resnet18_dbn | 3class | Eaton, NAIP pre | 11798 / 49 | 0.745 ± 0.006 [0.728, 0.761] | 0.976 ± 0.005 [0.965, 0.984] | 0.988 | 0.032 |
| siamese_resnet18_dbn | 3class | Eaton, Maxar pre | 8025 / 42 | 0.733 ± 0.020 [0.712, 0.750] | 0.939 ± 0.040 [0.915, 0.951] | 0.995 | 0.030 |

**Scores above 0.99 (leakage check, hard-stop rule c).** Siamese EfficientNet-B0 reaches
0.991 on the Maxar-pre variant. Checked before reporting: the nearest Palisades and Eaton
buildings are 32 km apart; no Eaton crop is byte-identical to any Palisades crop; Eaton was
never used for training, selection or calibration. The level is explained by the post
image: on the 7,997 Eaton buildings whose post is WV03 `10400100A07CE400` (9.4° off-nadir,
0.32 m, the sharpest and most nadir post image in either event), every model scores
0.989–0.992 **whether the pre image is NAIP or Maxar**; on the 3,801 GE01-post buildings the
same models score 0.971–0.978. Eaton is also flatter suburban terrain with fewer hillside
shadows than Palisades.

Conclusions: the Palisades models transfer to Eaton without loss (post-only 0.976–0.988,
Siamese 0.980–0.981); paired again shows no consistent advantage over post-only; the
difference model again fails when the pre sensor changes (0.900 with Maxar pre). 3-class
transfer matches Palisades (macro-F1 0.73–0.77). Commercial and public buildings are the
weakest groups (macro-F1 ≈ 0.93–0.95, destroyed recall 0.88–0.94).

### Zero-shot by structure type (Eaton, NAIP pre, 3-seed mean)

| model | structure type | n | destroyed | macro-F1 | destroyed recall |
|---|---|---|---|---|---|
| post_only_resnet18 | residential_single_family | 11040 | 5646 | 0.978 | 0.979 |
| post_only_resnet18 | residential_multi_family | 311 | 95 | 0.973 | 0.972 |
| post_only_resnet18 | commercial | 249 | 94 | 0.934 | 0.908 |
| post_only_resnet18 | public_institutional | 185 | 59 | 0.939 | 0.893 |
| post_only_resnet18 | mixed_commercial_residential | 13 | 5 | 0.945 | 0.933 |
| siamese_resnet18_dbn | residential_single_family | 11040 | 5646 | 0.982 | 0.976 |
| siamese_resnet18_dbn | residential_multi_family | 311 | 95 | 0.984 | 0.972 |
| siamese_resnet18_dbn | commercial | 249 | 94 | 0.942 | 0.883 |
| siamese_resnet18_dbn | public_institutional | 185 | 59 | 0.933 | 0.881 |
| siamese_resnet18_dbn | mixed_commercial_residential | 13 | 5 | 1.000 | 1.000 |
| difference_resnet18 | residential_single_family | 11040 | 5646 | 0.974 | 0.975 |
| difference_resnet18 | residential_multi_family | 311 | 95 | 0.967 | 0.965 |
| difference_resnet18 | commercial | 249 | 94 | 0.928 | 0.894 |
| difference_resnet18 | public_institutional | 185 | 59 | 0.925 | 0.887 |
| difference_resnet18 | mixed_commercial_residential | 13 | 5 | 0.947 | 1.000 |
| siamese_efficientnet_b0_dbn | residential_single_family | 11040 | 5646 | 0.988 | 0.992 |
| siamese_efficientnet_b0_dbn | residential_multi_family | 311 | 95 | 0.981 | 0.979 |
| siamese_efficientnet_b0_dbn | commercial | 249 | 94 | 0.952 | 0.940 |
| siamese_efficientnet_b0_dbn | public_institutional | 185 | 59 | 0.950 | 0.938 |
| siamese_efficientnet_b0_dbn | mixed_commercial_residential | 13 | 5 | 0.947 | 1.000 |
| post_only_resnet18_nomask | residential_single_family | 11040 | 5646 | 0.981 | 0.975 |
| post_only_resnet18_nomask | residential_multi_family | 311 | 95 | 0.985 | 0.965 |
| post_only_resnet18_nomask | commercial | 249 | 94 | 0.952 | 0.915 |
| post_only_resnet18_nomask | public_institutional | 185 | 59 | 0.941 | 0.893 |
| post_only_resnet18_nomask | mixed_commercial_residential | 13 | 5 | 1.000 | 1.000 |

### Secondary: fine-tuned on Eaton train blocks (clearly not zero-shot)

Both rows are scored on the same Eaton test blocks only.

| model | Eaton test variant | n / blocks | macro-F1 | destroyed recall |
|---|---|---|---|---|
| post_only_resnet18_nomask (zero-shot) | uniform_naip | 1782 / 5 | 0.979 ± 0.003 [0.962, 0.988] | 0.978 ± 0.010 [0.874, 0.983] |
| eaton_ft_post_only_resnet18_nomask (fine-tuned) | uniform_naip | 1782 / 5 | 0.989 ± 0.000 [0.983, 0.993] | 0.993 ± 0.001 [0.946, 0.998] |
| post_only_resnet18_nomask (zero-shot) | maxar_pre | 1017 / 4 | 0.986 ± 0.001 [0.922, 0.990] | 0.979 ± 0.002 [0.741, 0.984] |
| eaton_ft_post_only_resnet18_nomask (fine-tuned) | maxar_pre | 1017 / 4 | 0.991 ± 0.000 [0.969, 0.996] | 0.988 ± 0.001 [0.889, 1.000] |

Fine-tuning the validation-selected model (`post_only_resnet18_nomask` seed 42, ≤ 10 epochs at
lr 1e-4 on 7,869 Eaton train-block buildings, three data-order seeds; Eaton validation chose
the epoch and temperature) adds about +0.010 macro-F1 on the Eaton test blocks. The Eaton test
split has only 5 blocks (4 with Maxar pre), so its intervals are wide and the gain is not
established; zero-shot remains the primary cross-event result.

# Round 4: label-noise audit and final model (2026-11-05)

## Label-noise audit (no relabelling)

Flag rule: every one of the 6 runs (post-only and Siamese ResNet-18, seeds 17/23/42) predicts
the other class with p > 0.9 (p(destroyed) < 0.1 for a destroyed label). Applied to Palisades
validation (1,130), spatial test (2,668), western-edge test (1,460), and Eaton with NAIP pre
(11,798) and Maxar pre (8,025): 43 flagged views of **33 unique buildings**, each inspected
(pre, post, mask). Per-record findings are local only (`outputs/phase3/label_audit/`).

| category | unique buildings | description |
|---|---|---|
| DINS point on neighbour | 19 | point-to-footprint association reached an adjacent structure (mostly `single_nearby_10m`, `multi_nearby`, flagged/fallback footprints); the imaged building contradicts the label, its neighbour matches it |
| label likely wrong | 11 | clean match, but the post image contradicts the DINS class (e.g. intact roof labelled Destroyed, rubble labelled Affected/Minor/No Damage); some may be damage invisible from above |
| footprint offset | 2 | narrow or strip footprint not on the main structure |
| genuine model error | 1 | partly standing structure with debris that the models call not destroyed |
| occlusion | 0 | |

Flagged rate: 6 of 1,130 Palisades validation, 5 of 2,668 spatial test, 3 of 1,460
western-edge, 21 of 11,798 and 8 of 8,025 Eaton views (0.1–0.5%). Labels split 24 destroyed
/ 19 not destroyed.

**Sensitivity analysis (clearly secondary).** Primary results use the full test sets. Removing
the "label likely wrong" and "point on neighbour" records changes macro-F1 by only +0.001 to
+0.003:

| model | test set | macro-F1, full (primary) | audited records removed (sensitivity) | removed |
|---|---|---|---|---|
| post_only_resnet18 | Palisades spatial | 0.9823 | 0.9844 | 5 |
| post_only_resnet18 | Palisades western edge | 0.9766 | 0.9797 | 3 |
| post_only_resnet18 | Eaton NAIP pre | 0.9765 | 0.9780 | 19 |
| siamese_resnet18_dbn | Palisades spatial | 0.9821 | 0.9841 | 5 |
| siamese_resnet18_dbn | Eaton NAIP pre | 0.9807 | 0.9823 | 19 |
| post_only_resnet18_nomask | Palisades spatial | 0.9841 | 0.9861 | 5 |
| post_only_resnet18_nomask | Eaton NAIP pre | 0.9806 | 0.9822 | 19 |
| post_only_resnet18_nomask | Eaton Maxar pre | 0.9880 | 0.9889 | 8 |

This is circular by construction (records were selected because these models confidently
disagree), so it is an upper bound on label-noise effects, not a corrected score. The audit
only finds confident disagreements; it says nothing about labels the models agree with.

## Final models (D025, validation only)

| task | model | seed | validation macro-F1 (mean ± sd / released seed) | temperature | GPU batch-1 latency |
|---|---|---|---|---|---|
| binary | `post_only_resnet18_nomask` | 42 | 0.9834 ± 0.0028 / 0.9873 | 1.384 | 0.82 ms |
| 3-class | `post_only_resnet18` | 17 | 0.7909 ± 0.0147 / (seed 17) | 0.936 | 0.85 ms |

Frozen in `outputs/release/final_model/` and `final_model_3class/` (local, git-ignored) with the
checkpoint, config, temperature, run/train/evaluation records, the dataset manifest checksum
(uniform_naip manifest SHA-256 `33c2075517ce0b83…`), the code commit at freeze time
(`04143d7`; the freeze script itself is committed in the R4 commit) and a SHA-256 manifest.
Binary `model.pt` SHA-256 `bf9b0eea72257878…`, `model.onnx` `61897da6c35339d5…`; 3-class
`model.pt` `b29b16134bd5ed41…`, `model.onnx` `d396f96945eb0217…`. ONNX (opset 17, temperature
folded in) vs PyTorch on 200 Palisades test crops: max |Δlogit| 2.4 × 10⁻⁶ (binary) and
4.3 × 10⁻⁶ (3-class), below the 10⁻⁴ tolerance.

Released checkpoints on each test set (one seed each, evaluated once; 95% block CIs):

| released model | Palisades spatial | Palisades western edge (Maxar pre) | Eaton, NAIP pre (zero-shot) | Eaton, Maxar pre (zero-shot) |
|---|---|---|---|---|
| binary, macro-F1 | 0.984 [0.971, 0.988] | 0.979 [0.963, 0.989] | 0.983 [0.979, 0.986] | 0.987 [0.983, 0.990] |
| binary, destroyed recall | 0.977 | 0.949 | 0.978 | 0.980 |
| 3-class, macro-F1 | 0.743 [0.708, 0.769] | 0.738 [0.681, 0.768] | 0.759 [0.740, 0.777] | 0.775 [0.749, 0.799] |
| 3-class, destroyed recall | 0.978 | 0.949 | 0.986 | 0.989 |

# Round 5: inference tool, application and illustrative loss (2026-11-05)

**`emberestimate predict`** (`src/ember_estimate/inference.py`) runs the Phase 3 crop pipeline
on arbitrary inputs: footprints from a GeoJSON or a lon/lat bbox (ORNL/FEMA query), pre/post
rasters from paths or HTTPS URLs, 937.5 m tiles at 0.305 m, label-free stable mask, block
coarse alignment applied to pre, block histogram matching, 224 px crops, and the frozen model
with its validation temperature (PyTorch or ONNX Runtime). Output is EPSG:4326 GeoJSON with
P(destroyed) or class probabilities, class, calibrated confidence and flags (low confidence
< 0.8, missing/fallback footprint, accessory/small structure, georeference fallback, large
shift > 15 m, nodata > 20%). Only an identifier, structure type and footprint source are copied
from the input. Covered by `tests/test_inference.py` (synthetic rasters and a tiny model;
input address/owner fields are dropped; ONNX and PyTorch agree to < 1e-5).

**Equivalence and throughput.** On the densest Palisades block (1,301 buildings, NAIP pre and
Maxar post GeoTIFFs), `predict` on the raw rasters reproduces the frozen-crop predictions
exactly (100% class agreement, median |Δp| 0.0000). End to end, including raster windowing,
resampling, alignment and cropping: **266 buildings/s on the RTX 4070** (model 0.9 s of 4.9 s),
117 buildings/s on CPU with PyTorch and 195 buildings/s on CPU with ONNX Runtime (4 threads).

**All records.** The final binary and 3-class models were run over every Palisades (12,081) and
Eaton (18,205) record (local GeoJSON + block summaries under `outputs/phase3/predictions/`).
Over tier_A + tier_B buildings, predicted destroyed vs DINS destroyed: Eaton (out of sample)
5,839 vs 5,899 (−1.0%; expected count from probabilities 5,838); Palisades 5,182 vs 5,210 (this
includes training buildings and is not an out-of-sample estimate).

**Application.** Real-model pages are opt-in (`EMBER_REAL_MODEL=1`), refuse to render unless
Streamlit is bound to a loopback address (tested), and provide a predictions map, building
inspector (pre/post/mask, probability, DINS label, flags), error and audit galleries, and the
measured tables. The default remains the synthetic demonstration; its overview, performance,
efficiency and sources pages now state the measured Phase 3 aggregates. All 12 pages were
checked in a browser (screenshots local, `outputs/screenshots/phase3/`). Two bugs found in the
check were fixed: the map dropped MultiPolygon centroids and pydeck failed on dict-valued
columns.

**Illustrative loss (not actual losses).** 3-class probabilities × the documented hypothetical
ratio table collapsed to three classes (`configs/loss/illustrative_3class.json`), one
hypothetical cost interval ($300k / $500k / $800k) for every building, probability radius 0.1.
Palisades tier_A + tier_B (9,567 buildings): central $2.60 B, scenario envelope $0.69–5.64 B;
Eaton (11,798): central $3.02 B, envelope $0.79–6.77 B; block-level envelopes are in
`outputs/phase3/loss/illustrative_loss.json`. These are scenario envelopes for method
demonstration only: no building value, floor area, construction type or real ratio is observed,
and they are not insurance, appraisal or actual loss figures.

# Limitations and claims

**What is shown.** On Palisades held-out blocks and, zero-shot, on Eaton, a post-image
ResNet-18 reproduces the DINS destroyed/not-destroyed label for 97–99% of eligible residential
buildings (macro-F1 0.98), with calibrated probabilities (ECE ≈ 0.005) and no measurable benefit
from pre-fire imagery. Destroyed buildings are detected reliably; partial damage (Affected,
Minor, Major) is not.

**What is not shown or claimed.**
- Accuracy against verified ground truth: DINS labels are the reference and contain errors.
- Generalization beyond two January 2025 Los Angeles fires, their imagery dates, sensors and
  view geometries; results vary with the post image (≈ 0.97 GE01 vs ≈ 0.99 near-nadir WV03).
- Performance on sheds, motor and mobile homes, small (< 60 m²) or footprint-less structures,
  all excluded by D024, nor on the 223 Eaton buildings without post imagery.
- Severity grading: the damaged class has recall ≈ 0.3.
- Independent calibration: temperature and model selection use Palisades validation blocks
  from the same event; nearby blocks share neighbourhood-scale damage patterns.
- Statistical significance of small differences: three seeds and 30–49 test blocks.
- Any monetary loss: loss envelopes use one hypothetical cost per building and illustrative
  ratios; they are not insurance, appraisal or actual losses.
- Rights to publish data, crops, labels or weights: Maxar is CC BY-NC 4.0 and DINS reuse terms
  are unconfirmed; everything except code and aggregate results stays local.

**Process notes.** Round 1 ran before protocol revision 2 was written (its settings are the
registered ones). The first Siamese implementation shared BatchNorm across sensors (defect,
reported); the stratified-baseline loop and several pipeline bugs were found and fixed with
their fixes documented in the run log. Tier and split rules were revised twice (D023a, D024)
after QC gate failures, before any model training, without using labels to choose thresholds.

