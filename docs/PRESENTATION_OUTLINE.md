# Presentation outline — 14 slides (Phase 3 results)

1. **Question and boundary.** Can overhead imagery reproduce official building-damage
   inspections after the January 2025 LA fires? Research triage only; no insurance,
   engineering or appraisal decisions.
2. **Two fires, two roles.** Palisades: all 12,081 DINS records, training and held-out test.
   Eaton: all 18,428 records, zero-shot cross-event test only.
3. **A confound found before training.** One pre-fire Maxar capture covered 14.5% of
   Palisades buildings at 21% destroyed vs 63% elsewhere → NAIP pre for everyone; Maxar
   pre as a separate test.
4. **Pipeline.** DINS point → footprint (ORNL/FEMA, Microsoft fallback) → 937.5 m tiles at
   0.305 m → block phase-correlation shift → 224 px crops + mask → QC tiers.
5. **Quality gates.** Fresh contact sheets ≤ 2.5% strict error per sheet; no metadata or
   location leakage (block-split AUC 0.50); shed/motor-home exclusion and block splits
   introduced after the first gate check, before training.
6. **Models.** Post-only, difference, Siamese (shared conv, separate BatchNorm);
   ResNet-18, EfficientNet-B0, MobileNetV3-small; three seeds; validation-only selection.
7. **Headline.** Binary macro-F1 0.982 [0.971, 0.987] Palisades test; 0.976–0.988 Eaton
   zero-shot; ECE ≈ 0.005. Use `reports/figures/phase3/confusion_post_only_resnet18_binary.png`
   and `reliability_binary_spatial.png`.
8. **Paired vs post-only.** Pooled difference −0.0003 [−0.005, +0.003]; pre-dependent models
   break when the pre sensor changes (difference model 0.77 on Maxar pre).
9. **Severity is the hard part.** 3-class macro-F1 0.74; damaged recall 0.31
   (`confusion_post_only_resnet18_3class.png`).
10. **Efficiency.** All backbones within 0.003; ResNet-18 0.85 ms GPU batch-1;
    MobileNetV3-small 17.7k crops/s; 266 buildings/s end to end
    (`accuracy_vs_latency_binary.png`).
11. **Cross-event check.** Eaton scores ≈ 0.99 explained by a near-nadir WV03 post image,
    after a leakage check (32 km apart, no shared crops).
12. **Where it disagrees with DINS.** 33 confident disagreements: 19 inspection points on the
    neighbouring structure, 11 likely label errors, 2 footprint offsets, 1 model error.
13. **Tooling.** `emberestimate predict` (PyTorch/ONNX, review flags, no addresses);
    local-only real-model app; illustrative loss envelopes clearly hypothetical.
14. **Limits and next steps.** Two fires, in-event calibration, accessory structures excluded,
    partial damage unresolved, DINS reuse terms unconfirmed; expert adjudication and an
    independent event next.

Figures are plots only. Never insert Maxar crops, DINS-labelled imagery or real-model app
screenshots into a public talk: Maxar is CC BY-NC 4.0 (attribution, noncommercial) and DINS
reuse terms are unconfirmed. Paper and thesis sources are standalone `.tex` files; compilation
could not be attempted on this machine (no TeX toolchain installed).
