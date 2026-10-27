# Presentation outline — 13 slides

1. **Problem and evidence boundary.** Visible damage triage; no engineering/insurance decisions.
2. **Eaton and Palisades.** Selected pilot neighborhoods, source/date differences, no prevalence claim.
3. **Data flow.** Paired RGB → footprint/inspection linkage → QC → optional context → review.
4. **Source roles and rights.** Maxar/NOAA/NAIP imagery, DINS labels, ORNL footprints, coarse NASA context.
5. **Exact pilot audit.** 157 total; Eaton 11 accepted/39 review, Palisades 107 review; no negatives accepted.
6. **Registration evidence.** Regional pixel/meter before/after; local 48/50 and 6/107 support; unmeasured cases retained.
7. **Training gate.** Real training zero; xBD registration/terms; generated-data fallback clearly separate.
8. **Model diagram.** Shared encoder pre/post embeddings + absolute difference → class head; optional mask/context.
9. **Results status.** Real accuracy, paired benefit, subgroup performance and calibration: not yet measured.
10. **Engineering efficiency.** Four modes/backbones, 32 RTX 4070 cases; random weights; measured latency/memory.
11. **Application.** Show outputs/screenshots/overview.jpg and synthetic building-inspection capture; prominent fictional-data warning.
12. **Loss sensitivity.** Expected ratio × replacement cost, bounded scenarios; all current dollars hypothetical.
13. **Limitations and next work.** Expert identity/control/label review, accepted class support, rights, external events, calibrated costs; future WRF-SFIRE design only.

Source figures: reports/figures/data_flow.png, model_diagram.png, engineering_latency.png and
clearly labeled synthetic diagnostic
figures. Never insert restricted imagery or label screenshots into a public talk without
source permission. Do not replace unmeasured scientific results with synthetic accuracy.
Paper and expanded thesis sources are standalone .tex files. Built-in compilation was attempted
but blocked by an unavailable uncached compiler bundle; no PDF/layout verification is claimed.
