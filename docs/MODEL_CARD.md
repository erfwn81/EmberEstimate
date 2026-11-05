# Model card — EmberEstimate Phase 3 building-damage classifiers

Status (2026-11-05): two research models are frozen locally (`outputs/release/final_model/`,
`final_model_3class/`, git-ignored). No weights are published: they inherit Maxar CC BY-NC 4.0,
unconfirmed DINS reuse terms and ImageNet research-only initialization. Full evidence:
PHASE3_RESULTS.md, decisions D021–D026.

## Models

| | binary (released) | 3-class (released) |
|---|---|---|
| Task | destroyed vs not destroyed | no_damage / damaged (Affected + Minor + Major) / destroyed |
| Architecture | ResNet-18, post-image only, no mask channel (`post_only_resnet18_nomask`), 11.18 M parameters | ResNet-18, post-image only, footprint-mask 4th channel (`post_only_resnet18`), 11.18 M |
| Input | 224 × 224 px RGB crop at 0.305 m (68 m), centred on the building footprint, ImageNet normalization | same plus footprint mask |
| Initialization | torchvision ImageNet-1K (hash in TRAINING_ENVIRONMENT.md) | same |
| Training data | `emberestimate-palisades-v0.3` uniform_naip, train blocks, tier_A + tier_B: 5,469 buildings (3,293 destroyed) | same |
| Selection | D025: best Palisades validation macro-F1 within 0.005, then fastest; seed 42 | D025; seed 17 |
| Calibration | temperature 1.384 fitted on Palisades validation | temperature 0.936 |
| Files | `model.pt` SHA-256 `bf9b0eea72257878…`, `model.onnx` `61897da6c35339d5…` | `model.pt` `b29b16134bd5ed41…`, `model.onnx` `d396f96945eb0217…` |
| Inference | 0.82 ms GPU batch-1 (RTX 4070 fp16); 266 buildings/s end to end on GPU, 195/s ONNX CPU | 0.85 ms |

Training: AdamW 3e-4 / 1e-4, cosine, ≤ 30 epochs, early stopping on validation macro-F1
(patience 5), batch 64, AMP, inverse-sqrt class weights, train-only flips/rotations, colour
jitter and ±10 px pre-vs-post shift.

## Evaluation (agreement with DINS labels; each test set scored once)

| released model | Palisades spatial test (2,668) | Palisades western edge, Maxar pre (1,460) | Eaton zero-shot, NAIP pre (11,798) | Eaton zero-shot, Maxar pre (8,025) |
|---|---|---|---|---|
| binary macro-F1 [95% block CI] | 0.984 [0.971, 0.988] | 0.979 [0.963, 0.989] | 0.983 [0.979, 0.986] | 0.987 [0.983, 0.990] |
| binary destroyed recall | 0.977 | 0.949 | 0.978 | 0.980 |
| 3-class macro-F1 | 0.743 [0.708, 0.769] | 0.738 [0.681, 0.768] | 0.759 [0.740, 0.777] | 0.775 [0.749, 0.799] |

3-seed means for every configuration are in PHASE3_RESULTS.md. Binary ECE after temperature
scaling is about 0.005 (Palisades). The 3-class "damaged" class has recall ≈ 0.3 and precision
≈ 0.35: Affected/Minor/Major damage is largely not distinguishable from no damage in 0.3 m
overhead imagery. Paired pre/post models do not beat post-only (pooled difference −0.0003
[−0.005, +0.003]); the difference model fails when the pre sensor changes.

Subgroups: single- and multi-family residences dominate (≈ 93% of test buildings). Commercial
and public buildings on Eaton score lower (macro-F1 0.93–0.95, destroyed recall 0.88–0.94);
other Palisades groups have too few test buildings to evaluate. Sheds, motor and mobile homes
and footprints < 60 m² are excluded from training and evaluation (D024): no claim covers them.

## Intended use and limits

Research and method development: estimating visible damage to residential buildings from
overhead imagery of the January 2025 Palisades and Eaton fires, with human review of flagged
or uncertain outputs. Not validated for other fires, regions, seasons, sensors or off-nadir
geometries; scores depend strongly on the post image (near-nadir WV03 ≈ 0.99, GE01 ≈ 0.97 on
Eaton). Labels are DINS inspection categories with measured noise (label audit: 33 confident
disagreements, mostly DINS points matched to a neighbouring structure). Validation and
calibration are in-event (Palisades blocks), not an independent event. Hidden interior damage,
canopy occlusion, footprint errors and acquisition dates limit what any overhead model can see.

Prohibited: automatic insurance denial or settlement, final engineering or habitability
decisions, property valuation, owner profiling, or treating "no visible damage" as proof of no
damage. Loss figures produced with these probabilities are hypothetical scenario envelopes.
See RESPONSIBLE_USE.md.

## History

Phases 0–2 produced only generated-data smoke checkpoints; no real classifier existed before
Phase 3. The earlier synthetic-only gate (D019–D020) is superseded for Phase 3 by protocol
revision 2.
