# Phase 1 feasibility report

Date: 2026-10-26. **A real local path connecting pre/post imagery, footprint, official damage
label and structure type is demonstrated for 20 visually inspected Eaton examples.** This is
a research feasibility milestone. No training, full dataset, application or loss estimates exist.

## Recommended initial source roles

Use Maxar's January 1 / January 10 Eaton imagery for the noncommercial local pilot. Both
selected STAC items cover the same grid in EPSG:32611 and expose visual COGs. Sensor GSD is
0.36 m pre / 0.42 m post; output pixel posting is 0.30517578125 m for both. Upsampling does not
create additional optical detail. Early post-fire imagery may precede the final inspection and
must be checked against damage progression. Larger regional collection extents do not prove
valid pixels at a target, so pilot nodata checks are required.

Use official DINS inspection fields as labels, ORNL/FEMA polygons as a starting footprint
source, and retain inspection structure type separately from modeled footprint occupancy. A
California FIPS filter made the footprint query usable after unfiltered service timeouts.
An existing county LARIAC/DINS join is a potential cross-check after its terms/join quality are
audited. County mirrors are not independent validation labels.

Use NASA AVIRIS-3 spectral/burn context, Sentinel-1 change and OPERA/HLS/Landsat/FIRMS features
as auxiliary inputs later. Their building-detail limits and sensor roles are documented in
DATA_SOURCE_INVENTORY.md. Do not substitute radar-change pixels for official inspections or
claim NASA alone supports fine visible-damage classification. No NASA raster has yet been
ingested into the pilot: NASA inclusion is established in the research design/source review,
and actual feature extraction remains a later implementation task.

NAIP is a plausible public pre-fire alternative; a corrected local USDA catalog query returned
May 8, 2024 imagery. NOAA ERI is a promising CC0 post-fire alternative, but its ISO catalog date
(Jan 27) conflicts with Jan 28 S3 filenames; exact tile capture metadata/GSD require inspection.
The final primary-image source is not frozen beyond the small Maxar pilot.

## Observed pilot evidence

50 official inspection points, 53 footprint polygons, 38 unique candidate associations,
12 unmatched points. Two galleries render 28 candidates, each with both captures, polygon,
inspection point, original damage and structure type. Codex visual review accepted 20 for local
feasibility and referred 8 for expert review. See PILOT_VISUAL_REVIEW.md for per-example reasons.
This is not a human engineering review. All accepted examples are residential/destroyed;
minor/major/affected/no-damage visual separability and other structure types remain untested.

The snapshots use explicit CRS, URL, UTC retrieval timestamp, byte count and SHA-256. Query
records omit owner, address and photo fields. No truncated response is used in the accepted
pilot. Polygon boundary, shared, overlapping, invalid and complex cases are rejected for review.
The source records and imagery remain local and ignored by Git.

## Storage estimate and download decision

Selected Maxar visual objects: 101,257,686 + 84,749,633 = **186,007,319 bytes** in full.
HEAD confirms byte-range support; local galleries read crop windows. Actual network range
volume is not measured, so do not report an observed download reduction. Each response to the
metadata tool is capped at 2 MB; pilot queries are tens of KB. Full statewide imagery is not
needed. No >10 GB request or download was made.

Planning arithmetic only: 20 pairs of 256×256 RGB uint8 crops require 7.86 MB before compression;
20 single-channel masks add 1.31 MB. A 10,000-building version would require about 4.59 GB for
those raw crops and masks alone. Source rasters, auxiliaries, augmentation caches and checkpoints
are additional. Disk space at audit was 171 GB free. Approval must be requested before any
single/grouped transfer expected to exceed 10 GB, even when many individual files are smaller.

## Remaining constraints and decisions

- DINS public terms provide a disclaimer, without an explicit redistribution grant in the
  inspected fields. Local public-service inspection is kept separate from permission to publish
  records, derived labels, photographs or weights. Resolve those uses before distribution.
- Maxar is noncommercial; the current pilot does not establish rights for a commercial app.
  NOAA/NAIP alternatives need actual tile verification before substitution.
- Registration is visually plausible but unmeasured. CRS agreement alone is insufficient.
  Phase 2 needs alignment residuals, exclusion thresholds, mask QC and date consistency.
- USA Structures can be stale/missing/merged; 12 of 50 DINS points did not have unique containing
  footprints. Accessories were not accepted here. Audit and review rather than silently drop types.
- Strong class imbalance and only two LA events limit evaluation. A third event or pre-registered
  external development protocol is needed for event-disjoint model selection and calibration.
- GPU PCI identity is RTX 4070; driver failure prevents VRAM/CUDA measurement and GPU training.
- Exact NASA granules, frozen county terms, xBD accepted release terms, NSI value vintage/year,
  assessor-use terms and independent FEMA building labels remain unresolved discovery items.

## Gate and next action

Phase 0 and the local Phase 1 feasibility milestone are complete. The sample demonstrates
source linkage, with limitations made explicit. It does **not** authorize public data release or
establish a ready five-class training dataset. Current user brief authorizes only Phases 0/1.

Next phase, when authorized: measure pilot registration, adjudicate uncertain associations,
broaden damage/structure-type coverage, resolve source-use terms for intended outputs, then
freeze an event-aware pilot dataset. Do not train until those Phase 2 checks pass. The separate
WRF-SFIRE checkout was not touched.
