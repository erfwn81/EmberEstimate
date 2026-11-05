# Responsible use

EmberEstimate is a research and preliminary-assessment system, not an insurance-adjustment,
engineering-inspection or property-appraisal system. Image interpretation describes visible
physical building damage only. It cannot establish structural safety or habitability.

Do not use it to decide insurance coverage or final payments, land-value changes, complete
contents losses, health effects, business interruption, emotional/social loss, legally verified
repair costs, or final engineering findings. No validated real predictions or actual structural-loss
estimates exist. Generated demonstration probabilities and dollar scenarios are fictional.

Keep original inspection categories and provenance. Unknown/inaccessible records require review,
not automatic assignment to no damage. Distinguish auxiliary radar change from ground truth.
Preserve structure type and report performance separately; accessory structures may have poorer
coverage. Report smoke, shadows, registration, demolition, occlusion and temporal change.

Later outputs must include calibrated probabilities, review flags, cost source/year, explicit
assumptions and sensitivity ranges. These ranges are not statistical confidence intervals unless
validated as such. Severe-damage false negatives require explicit analysis. Two fires cannot
establish strong geographic generalization. Owner information and exact private addresses must
not appear in public demonstrations. Respect source-specific licenses and attribution.

Explicitly prohibited: automatic insurance denial, final claim settlement, final engineering
decisions, owner profiling, use outside evaluated geography without validation, and treating
“no visible damage” as proof of no damage. No evaluated operational geography exists yet.

The application defaults to synthetic examples. Local QC mode is opt-in and loopback-only;
it does not grant publication rights to DINS, Maxar or third-party NASA products. Official
label display is disabled by default while downstream terms are unresolved. Do not upload
the local dataset, restricted screenshots or checkpoints to a public demonstration.

Source rights, expert adjudication and scientific validity are separate gates. A model with
high synthetic accuracy, or a fast untrained architecture, is not evidence of safe assessment.
Loss scenario envelopes are not calibrated confidence intervals or claim-payment estimates.

## Phase 3 real models (2026-11-05)

Phase 3 trains real classifiers on DINS-labelled Palisades buildings and tests them on held-out
Palisades blocks and, zero-shot, on Eaton. Their scores measure **agreement with DINS
inspection labels** on two January 2025 fires at the stated imagery and dates; they are not
validated accuracy against ground truth, not an operational performance guarantee and say
nothing about other fires, regions, seasons or sensors. DINS labels themselves contain errors
(see the label audit in PHASE3_RESULTS.md); no label was changed.

`emberestimate predict` outputs are research estimates of visible damage with calibrated
probabilities (temperature fitted on Palisades validation blocks only) and review flags: low
confidence, missing or fallback footprint, accessory/small structure, georeference fallback,
large shift and high nodata. Flagged buildings require human review. The output drops every
input attribute except an identifier, structure type and footprint source.

The real-model app pages are off by default (`EMBER_REAL_MODEL=1`), refuse to render unless the
server is bound to a loopback address, and show restricted material (Maxar NC imagery, DINS
labels). Do not screenshot them for publication or expose them on a network.

Illustrative loss totals combine model probabilities with analyst-selected hypothetical ratios
and one fixed hypothetical cost per building. They are scenario envelopes for method
demonstration, not losses, valuations, appraisals or claim estimates.
