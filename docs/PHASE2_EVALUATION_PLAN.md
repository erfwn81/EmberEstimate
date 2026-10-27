# Event-aware development recommendation

No model has been trained. The current QC freeze is not adequate for a five-class experiment:
it has no major-damage records, two minor-damage records, and only 11 fully accepted QC records,
all Eaton/residential/destroyed. Even a binary classifier would lack accepted negative examples.
Do not start training simply because the record table contains 157 rows.

Keep the canonical five-class crosswalk and original strings. Do not silently merge classes.
After registration, associations and permission gates are resolved, consider these alternatives:

| Option | Scientific cost / gate |
|---|---|
| Destroyed vs non-destroyed | Easier roof/debris question, but erases severe non-destroyed damage and hides affected/minor/major distinctions. Requires reliable negatives and explicit severe-damage analysis |
| No visible damage / non-destroyed damage / destroyed | Pools inspection severities with different meanings; affected/minor may be invisible overhead. Needs expert crosswalk and visible-label adjudication |
| Five original classes | Preserves intended question but needs substantially more reliable minor/major examples across events/types |
| Additional wildfire events | Improves event-disjoint development; shifts geography, sensors, inspection methods and class definitions |

Recommendation: resolve data readiness first, retain five-class labels, and pre-register a
binary **sensitivity analysis**, not a replacement taxonomy. An expert must assess whether the
inspection categories answer the intended visible-image damage question. Model choice cannot
repair a label/observation mismatch.

For eventual event-disjoint development, prefer external wildfire events for training and
validation, and keep both LA fires as independently reported target-event evaluations. The
official [xView2 baseline repository](https://github.com/DIUx-xView/xView2_baseline) identifies
`santa-rosa-wildfire` and `socal-fire` as candidate external collections. Verify actual release,
fire boundaries, dates, sensors, damage definitions, overlap, usage terms and event IDs before
choosing them. No xBD images/labels/weights were downloaded. Do not assume its code license
licenses the imagery. xBD's minor/major categories are not DINS percentage categories.

If only Eaton and Palisades remain available, use leave-one-fire-out transfer with a fixed,
externally developed configuration; report both directions as exploratory. Two events cannot
supply independent train/validation/test event groups. Calibration, review thresholds, class
merges, source selection and cost ratios must never be tuned on a final held-out event. Current
dataset_split values remain unassigned; no neighboring buildings have been randomly split.

Current event/source confounding must also be resolved: Eaton uses Maxar pre/post, Palisades
NAIP pre/Maxar post. A geographic transfer would also change pre-image source. Evaluate a common
NAIP/NOAA source pair after its registration checks, or explicitly measure that domain shift.
NASA context dates must precede the declared assessment cutoff; the radar product is an
auxiliary feature, not an alternative ground-truth source.

Exact Phase 3 recommendation: **do not train yet**. First obtain accepted Palisades and
non-destroyed/negative records, measure remaining local alignments, adjudicate shared/accessory
footprints, resolve intended training rights, freeze a revised dataset if inputs change, and
verify external development events. Then, with Phase 3 authorization, implement majority,
post-only, difference/tabular and compact paired baselines with untouched event-level tests.
