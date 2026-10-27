# Eaton pilot visual feasibility review

Reviewed 2026-10-26 by Codex using rendered paired imagery, not by an engineer or a human
damage-inspection expert. This is a visual identity/visibility feasibility review, not independent
verification of official damage labels. Original images and source identifiers remain local.

Sources: Maxar January 1 / January 10, 2025 visual COGs, ORNL/FEMA USA Structures polygons,
CAL FIRE Eaton DINS damage and structure-type fields. Source hash evidence is in
SOURCE_SNAPSHOTS.json. Gallery imagery is CC BY-NC 4.0; do not copy it into Git.

The bounded neighborhood query returned 50 inspections and 53 polygons. Strict unique
point-in-polygon matching produced 38 candidate chains; 12 points had no containing polygon.
The first 20 and eight additional candidates were rendered and inspected in full-resolution
contact sheets. No nodata/dtype flag appeared. No classification or geospatial-accuracy metric
is claimed. The outlines appear plausibly associated, but registration residuals are unmeasured.

| Local example suffix | Decision | Visual observation |
|---|---|---|
| 01 | accepted for feasibility | Same compact roof location; clear post-fire debris |
| 02 | accepted for feasibility | Distinct main-building outline and post-fire debris |
| 03 | needs expert review | Affected label; substantial tree/shadow occlusion limits visible severity |
| 04 | accepted for feasibility | Roof and footprint association apparent; post-fire debris |
| 05 | accepted for feasibility | Roof/debris pair with identifiable street context |
| 06 | needs expert review | Deep shadow obscures much of pre/post target |
| 07 | accepted for feasibility | Identifiable roof, footprint and post-fire debris |
| 08 | accepted for feasibility | Distinct target roof and debris outline |
| 09 | accepted for feasibility | L-shaped target association remains visible |
| 10 | accepted for feasibility | Main roof and debris correspondence apparent |
| 11 | accepted for feasibility | Elongated outline plausible; tree overlap requires later mask QC |
| 12 | needs expert review | Utility/accessory label and vegetation require closer identity review |
| 13 | needs expert review | Partial roof visibility and tree cover make association less certain |
| 14 | accepted for feasibility | Large roof/footprint association and debris visible; shadows retained |
| 15 | accepted for feasibility | Compact target distinguishable from adjacent roof |
| 16 | accepted for feasibility | Rotated target roof and rubble association apparent |
| 17 | accepted for feasibility | Compact structure visible in both views |
| 18 | accepted for feasibility | Distinct roof and post-fire remnant at same location |
| 19 | accepted for feasibility | Target outline and pre/post correspondence plausible |
| 20 | accepted for feasibility | Large roof and debris location apparent; edge vegetation retained |
| 21 | needs expert review | Heavy pre-fire canopy/shadow obscuration |
| 22 | accepted for feasibility | Partial canopy but identifiable roof and debris correspondence |
| 23 | accepted for feasibility | Roof geometry and debris footprint identifiable despite canopy |
| 24 | accepted for feasibility | Distinct compact roof and post-fire debris |
| 25 | needs expert review | Utility/accessory target substantially shadowed |
| 26 | accepted for feasibility | Roof edge and debris correspondence identifiable; shadow flag retained |
| 27 | needs expert review | Shadow/canopy covers much of target in both views |
| 28 | needs expert review | Dark target under vegetation cannot support confident visible-damage reading |

Result: **28 inspected candidates, 20 accepted for local feasibility, 8 requiring expert review**.
The accepted subset contains only DINS destroyed records and residential structure types.
It establishes a local matching path, not five-class separability, accessory-building coverage,
registration accuracy, unbiased prevalence or model accuracy. Do not generalize it to all types.
The utility examples are preserved for review, not silently reclassified as residences.

Gallery locations:

- `outputs/pilot/eaton-pilot-01.png` through `20.png`, with manifest and qc.json.
- `outputs/pilot_more/eaton-pilot-21.png` through `28.png`, with manifest and qc.json.

The raw gallery manifests preserve the initial `pending_visual_review` acquisition state.
This separately versioned review log supplies subsequent decisions without overwriting source
evidence. Local accepted records still carry unmeasured-registration, early-capture and source-
terms flags. Full dataset creation, expert adjudication and redistribution remain separate gates.

## Phase 2 follow-up

The earlier 20 approvals were visual feasibility decisions, not registration certification.
Phase 2 measures 19 of their local registrations; example 22 lacks enough nearby stable ties
and remains explicitly unmeasurable. PHASE2_COUNTS.md lists every old example's pixel/meter
residual and disposition. More conservative association rules also find near/shared cases.

Codex inspected the 11 Eaton candidates that passed the measured association/geometry/coverage/
alignment checks, including their corrected pre/post/mask panels. All 11 show plausible target
roof/debris correspondence and are accepted for local QC; this is not engineering review.
Their immutable pseudonymous IDs and reviewer description are in configs/phase2-visual-decisions.json.

Twelve Palisades examples were inspected in outputs/phase2/review: P01–P02 minor residential,
P03 affected school, P04–P05 affected residential, P06–P08 destroyed accessory, P09–P11 no-damage
school and P12 no-damage accessory. All remain review. Minor/affected roofs are largely intact
overhead and need expert visible-label assessment; P02/P07/P12 lack a matched mask. School
records share a large footprint and conflicting original labels; accessory targets are small
or shadowed. Passing a regional or local alignment measurement does not resolve those identities.

Seven building-level source comparisons and two region overviews were also inspected. NOAA
generally gives clearer bright roof/debris detail in these samples; NAIP is softer and has
seasonal differences; Maxar shadows and view angle vary. No damage-accuracy claim follows.
The current freeze retains all 157 records: 11 accepted Eaton, 39 review Eaton, 107 review
Palisades, zero permanently rejected. Unreviewed cases remain review; missing/ambiguous matches
are retained, not deleted or silently reassigned. Source images and all galleries remain local.

The accelerated continuation groups all 146 review records by exact reason and retains a
recovery ledger. Existing evidence supports zero automatic promotions; no new official-label
adjudication is claimed. The local app can inspect private QC images, while its default
screenshots show generated shapes and fictional probabilities only. App demonstration
examples are not additional Eaton/Palisades feasibility or training records.
