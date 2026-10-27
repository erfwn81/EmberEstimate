# Source-aware label crosswalk

Proposed schema version 0.1; DINS domains directly inspected on 2026-10-26. Keep source,
original string and normalized label. Unknown is a review outcome, not a severity ordinal.

| Source | Original category | Project label | Interpretation / caveat |
|---|---|---|---|
| CAL FIRE DINS | No Damage | no_visible_damage | Inspection category; imagery visibility can differ |
| CAL FIRE DINS | Affected (1-9%) | affected | Preserve DINS definition; not automatically a monetary loss ratio |
| CAL FIRE DINS | Minor (10-25%) | minor | Preserve original category |
| CAL FIRE DINS | Major (26-50%) | major | Preserve original category |
| CAL FIRE DINS | Destroyed (>50%) | destroyed | DINS threshold is not 100% replacement cost |
| CAL FIRE DINS | Inaccessible | unknown_review | Exclude from supervised severity loss unless adjudicated |
| Any source | Null/unrecognized | unknown_review | Flag missing or unmapped category; never default to no damage |
| xBD | no-damage | provisional no_visible_damage | External annotation taxonomy; definition review pending |
| xBD | minor-damage | unmapped_external | Do not infer equivalence to DINS affected/minor percentages |
| xBD | major-damage | unmapped_external | Cross-dataset comparison needs documented expert adjudication |
| xBD | destroyed | provisional destroyed | Similar name does not establish identical annotation criteria |
| xBD | un-classified | unknown_review | No severity supervision |
| FEMA / county independent release | Not yet verified | unmapped_external | Inspect actual source definitions first |

The xBD source [paper](https://arxiv.org/abs/1911.09296) documents its building-damage
annotation setting; dataset release and accepted terms still require inspection. Do not train
a unified taxonomy from this provisional table. County portals exposing DINS retain the DINS
source identity. NASA likely-damage raster pixels do not receive inspection labels.

Current DINS aggregates support presence of all five intended severity categories, with strong
imbalance. Support after reliable matching/visibility filtering is not yet known. Preserve every
original structure type (including accessory/public/commercial) and evaluate each separately.

## Phase 2 status

The mapping is implemented in `src/emberestimate/schema.py`; unrecognized/missing categories
produce unknown_review and a review flag. No automatic xBD/DINS merge is implemented.
The pilot contains 86 no-damage, 7 affected, 2 minor, 0 major and 62 destroyed records. These are
all retained inspection records, not all accepted examples. All 11 accepted QC records are
destroyed/residential. Five-class feasibility is therefore not demonstrated. See
PHASE2_COUNTS.md for event/type cross-tables and PHASE2_EVALUATION_PLAN.md for scientific costs
of possible binary/three-class alternatives. Original labels are never changed based on roof
appearance alone. No final class-merging decision or training split was made.

## Research adapter continuation

The xBD adapter now preserves a separate `xbd_JDS4` taxonomy: no-damage=0, minor-damage=1,
major-damage=2, destroyed=3; un-classified/unrecognized cases are excluded with reasons.
Unknown structure type remains unknown. This is an internal source-specific index, not
a DINS equivalence decision. Training/evaluation reject automatic cross-taxonomy mixing.
Generated fixture labels and synthetic_shapes_5 are software-test categories, not official
damage observations. Real classifier training remains zero; DINS labels are never changed
from imagery. Any future class pooling needs scientific review and a protocol revision.
