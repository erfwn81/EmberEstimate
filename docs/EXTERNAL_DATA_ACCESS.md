# External wildfire data access and recovery audit

Gate D is used: synthetic software smoke tests only. Real training sample count is zero.
No inferred permission, fabricated xBD samples or automatic promotion of LA records.

## xBD

The [official rendered dataset page](https://xview2.org/dataset) states CC BY-NC-SA 4.0 and
provides a Register to Download link. [Registration](https://xview2.org/signup) requires user
details and acceptance of Rules/Terms. The user must register/sign in personally, inspect
the accepted release terms, obtain the download manifest and provide a local permitted
release. Record archive byte sizes before downloading; request approval if the grouped
transfer exceeds 10 GB. No credentials, account creation or agreement acceptance was attempted.

The [official baseline](https://github.com/DIUx-xView/xView2_baseline) identifies
santa-rosa-wildfire and socal-fire. PNG pre/post tiles pair with JSON pixel-coordinate building
WKT and damage properties; building IDs persist across views. xBD uses four damage classes
plus un-classified, with no verified general structure-type field. These differ from DINS.
Transferred polygons are not proof of subpixel registration; audit each release/pair.
The historical baseline's approximately 10 GB archive estimate is not a verified current
download size. Wildfire-only downloadable archives were not verified behind registration.

The implemented adapter will crop only explicitly selected wildfire events, join building
UIDs across views, retain source hashes and unclassified exclusions, and keep all crops
review-pending until registration/identity/use checks pass. Tests use a generated format
fixture, not xBD imagery. No actual xBD adapter integration is claimed without real files.

## Other primary-source candidates

- [BRIGHT v1.2](https://zenodo.org/records/15294434): multimodal optical/SAR, Hawaii 2023
  wildfire among its events; event-dependent label/image licenses, including NOAA optical
  imagery for Hawaii and CC BY-NC for most other optical events. The inspected train/val
  ZIP is 10.2 GB, exceeding the current unapproved download limit. No archive was fetched.
  A future approved event-specific/remote-window extraction needs a verified archive index,
  modality/label audit and event-disjoint protocol. It is not silently substituted for xBD.
- [USGS 2002–2022 building destruction/exposure release](https://catalog.data.gov/dataset/wildfire-building-destruction-and-exposure-in-the-conterminous-united-states-2002-2022):
  burned/unburned points, fire perimeters and summaries, not a ready paired RGB crop corpus.
  Reconstructing source imagery rights, dates, registration and footprint identity is a
  separate data-building task. No release-wide download or scientific run was attempted.
- [Marshall Fire reconnaissance](https://doi.org/10.17603/ds2-garb-1n48) is a primary
  reconnaissance resource, not a verified drop-in aligned overhead damage benchmark.
  It needs modality, licensing, building-label and split auditing before adoption.

## LA review ledger

Run scripts/audit_readiness.py on the unchanged v0.1 dataset. It records all 146 review cases
with original reasons/status, recovery method, evidence, new status, reviewer requirements
and source asset hashes. Its exact-reason event counts are in outputs/readiness/review_reasons.csv;
row-level evidence remains local. Reasons overlap; counts must not be summed as unique records.

No automatic recovery is justified by the existing evidence. Invalid/missing/shared footprint
cases require verified alternate geometry/identity; alignment cases need better imagery or
audited local references; visibility/type/label-interpretation cases require expert review.
The Phase 2 NOAA, road, photometric and five-control audits already produced zero newly
qualified Palisades cases. Re-running them without new evidence is not recovery. No case is
declared fundamentally unusable solely from a flag. No improved candidate version is created.
Accepted QC remains Eaton 11 / Palisades 0; actual classifier-eligible training rows remain zero.

Current class/type/source/footprint inventories are unchanged from PHASE2_COUNTS.md. All
inspection labels remain official original strings; no imagery-based relabeling is permitted.
