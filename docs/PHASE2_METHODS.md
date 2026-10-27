# Phase 2 dataset and quality methods

Phase 2 only. No machine-learning model is trained. Source snapshots and image assets remain
local, regardless of whether an individual source permits redistribution.

## Association and retention

Use EPSG:32611 coordinates in meters. A single point strictly inside a single valid, non-shared
footprint may be matched. A point on/outside an edge within 2 m gets a review proposal; multiple
nearby footprints remain ambiguous. Never silently select the nearest footprint. Multiple
inspections per footprint, positive-area polygon overlap, large (>2,500 m²) or multipart polygons,
unknown/post-event/>10-year-old footprint imagery, unknown structure type and accessories are
review cases. Invalid rings are not silently repaired. Holes and disjoint multipart geometries
are parsed explicitly. Missing footprints and all rejected records remain in the dataset.

Association confidence is an ordinal rule outcome (high/low/none), not a calibrated probability.
An old date is a staleness warning, not proof that a building changed. Original inspection type
and label remain alongside normalized values and footprint occupancy. Do not infer that every
accessory point should match the primary residential polygon. Duplicate building/event records
are explicitly flagged, including both sides of a shared footprint.

## Registration measurements

Use common UTM grids, then measure image correspondence independently of CRS agreement. Stable
reference corridors are selected visually from before/after pavement, curbs and field markings;
footprint buffers are excluded. Reference masks are versioned in
`configs/phase2-reference-masks.json`. Roof windows were tested separately and retained as an
excluded trial because mixed height/parallax features worsened Palisades held-out results.

The deterministic matcher attempts SIFT correspondences with ratio/mutual checks, normalized
template correlation with texture/peak/reverse checks, and forward/backward optical flow with
local appearance checks. Select correspondence families by support before fitting, never by
choosing the smallest validation residual. Hold out every third distinct tie before fitting a
robust translation. Report all held-out residuals without filtering them using the fitted shift.
Duplicate nearby SIFT locations are removed; ties are spatially correlated, so RMS is a geometric
QC diagnostic, not a statistical confidence interval or absolute geolocation accuracy estimate.

Initial thresholds are provisional and fixed independently of label accuracy:

| Disposition | Held-out RMS |
|---|---|
| accept | ≤1.5 output pixels **and** ≤0.5 m |
| review | ≤4 output pixels **and** ≤1.5 m |
| reject | Beyond either review limit |
| unmeasurable | Insufficient reliable texture/ties or inconsistent motion |

Regional fits need at least nine ties, five fitting inliers and at least three held-out ties.
For individual structures, use only reference ties within 120 m, refit using fitting ties, and
retain the held-out identities. At least five fitting and three held-out ties are required.
Do not substitute a successful distant regional fit for an unmeasured building-local residual.
Apply a candidate translation only when its held-out RMS improves. The comparison is exploratory
QC; it is not an unbiased estimate of the optimal correction's accuracy. Record pre/post errors,
shift direction, pixel posting, reference count and correction decision. Sparse/ambiguous cases
remain review cases. Synthetic integer/subpixel shifts test sign, units and recovery behavior.

An additional regression verifies that missing SIFT descriptors still permit the independent
NCC/LK fallbacks. The fix reproduces both frozen regional measurements exactly and does not
rewrite v0.1. Exploratory Palisades road/photometric/control-point trials are documented in
PHASE2_DELIVERY_REPORT.md. Their five proposed controls remain unapproved, and their outputs
are never consumed by the production builder or freeze.

## Image extraction and NASA context

Read only bounded local regions/remote ranges; cache and meter remote bytes. The Linux range
server runs separately from GDAL to avoid a Python-thread/GDAL I/O deadlock. It refuses full GETs,
unregistered assets, ignored Range headers and ranges over 32 MB; cumulative range reservations
are capped at 1 GB. Individual explicit exports are capped at 20 MB. The >10 GB approval rule
still applies to all future grouped transfers; these caps do not grant larger download authority.

Pre/post crops share a UTM transform and pixel posting, use actual validity/alpha masks and retain
nodata, flat-color and cropped-footprint flags. Output posting is distinct from sensor GSD. A
footprint mask represents the source building polygon, not visible damage or multistory floor area.
No image colors or label categories are used to invent ground-truth labels.

Lock USDA NAIP raster IDs to verified May 2024 acquisitions. Lock NASA service catalog raster 1
to January 9 for Eaton and raster 2 to January 13 for Palisades. NASA's processed radar-change
product has nominal 40 m resolution and angular posting about 0.000359326° in EPSG:4326. Extract
the native center-cell value and the mean of valid binary cells intersecting a 60 m context
buffer. These are coarse change indicators, not building probabilities or inspection labels.
255 is export nodata; 0 remains a valid “other” category, not proof of no building damage.
`nasa_valid_pixel` means raster-valid, not field-validated. Credit ESA/Copernicus, the analysts
Corey Scher and Jamon Van Den Hoek, and NASA Disasters. Selected source dates precede primary
post images; retain dates to prevent future-observation leakage in other experiments.

## Validation and freeze semantics

The schema requires identifiers, original/normalized type and damage, dates and sources, crop/
mask paths, geometry/CRS/GSD, association and alignment measurements, quality/review state, NASA
source/features, license state, split and dataset version. Structural errors fail a freeze;
quality issues are retained with review/reject dispositions. An accepted record may not contain
blocking validation issues. Source and asset checksums must match. No random building splits.

A versioned QC snapshot may include explicitly flagged review/rejected records. It is not a
training-ready release: training and redistribution rights remain unresolved for some inputs,
and sparse classes/local registration can prevent reliable use. Freeze manifest and records
use canonical sorted JSON, fixed creation time, source hashes and stable record ordering.
All accepted/review/rejected counts and limitations must be reported; do not label a review
record as accepted simply to increase dataset size.
