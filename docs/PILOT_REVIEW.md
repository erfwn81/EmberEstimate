# Phase 1 pilot review protocol

The local inspection scripts provide feasibility candidates, not a training dataset or expert
damage adjudication. No public owner information or addresses are requested. Keep generated
images/coordinates/manifests in ignored folders. Respect the noncommercial imagery terms.

## Reproduction

```bash
.venv/bin/python -m pip install -e '.[dev,pilot]'
.venv/bin/python scripts/discover_pilot.py
# If an acquisition failed, resume only hash-verified prior metadata:
.venv/bin/python scripts/discover_pilot.py --resume
.venv/bin/python scripts/inspect_pilot.py --metadata data/pilot_metadata
# Additional candidates used for the recorded review:
.venv/bin/python scripts/inspect_pilot.py --metadata data/pilot_metadata \
  --output outputs/pilot_more --offset 20 --count 8
```

Use a fresh `--output` directory to preserve previous galleries. Each metadata response is
capped at 2 MB. The selected two visual COGs total 186,007,319 bytes in full; the script checks
HEAD sizes against a 250 MB cap and uses byte-range windows. Read volume is not metered; no
full-region batch is authorized. No single/grouped download over 10 GB without user approval.

Pilot region: a deliberately small contiguous Eaton neighborhood, not a representative test set.
Selection favors uncomplicated unique point-in-polygon associations; the first 20 eligible
records are shown. This selection bias must not be used to report accuracy or class prevalence.
The script rejects truncated queries, ambiguous/shared matches, invalid and complex polygons.
It uses DINS structure type, keeping footprint occupancy separate. The exact query, timestamp,
CRS, source record IDs and hashes are preserved locally.

## Visual inspection

Open every generated pair at its original resolution. Cyan outlines show source footprints;
magenta marks show inspection points. Confirm that both views show the same structure, enough
of its roof/body is visible, the footprint follows the building rather than its neighbor, and
the inspection point has a unique plausible association. Examine shadows, smoke, vegetation,
lean, nodata, demolition and early post-fire timing. Inspect accessory/public/commercial examples
when available, and never promote occupancy to verified inspection structure type.

Keep original labels visible but do not change them merely because overhead imagery is
ambiguous. Mark each example accepted, rejected or needs expert review with a reason and
reviewer/date. Visual plausibility is not independent ground-truth verification. Registration
residuals remain unmeasured until a separate geospatial QC procedure is implemented.

Gate: 20 inspected chains, no unresolved identity/visibility/temporal problems for accepted
examples, documented footprint and label provenance, source terms recorded, and an explicit
feasibility decision. If fewer than 20 pass, expand the pilot carefully and repeat. Public dataset
or checkpoint redistribution remains gated on applicable DINS and image-source terms.
