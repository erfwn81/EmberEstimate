# Data card

## Versions and eligibility

Real QC version: emberestimate-pilot-v0.1, schema 1.0.0. Manifest checksum:
bed11b1c7988096a565445e9626c266199a5490ddffacb425f37b1cd6bc33e4d.
157 inspections: Eaton 50 (11 accepted/39 review), Palisades 107 (0 accepted/107 review),
zero permanently rejected. Accepted QC is not permission-cleared training eligibility.
Real classifier training count is zero. No improved candidate version was created.

Classes: 86 no damage, 7 affected, 2 minor, 0 major, 62 destroyed. Original structure types:
33 single-story SFR, 77 multistory SFR, 40 utility/miscellaneous, seven school. All accepted
records are Eaton residential/destroyed. Unknown types/labels are not assigned to a known class.
Inspect PHASE2_COUNTS.md for source-wide versus selected-pilot distinctions and exact tables.

## Collection and processing

Address-free bounded DINS points and ORNL/FEMA footprints; actual Maxar, NAIP and NOAA
windows; NASA-hosted processed radar context at nominal 40 m. Dates, optical GSD versus
posting, CRS, nodata, source hashes and selected services remain explicit. Native masks
and local registration measurements determine QC; common CRS alone is not sufficient.
Review cases are retained, not nearest-matched or relabeled to increase counts.

## Restrictions and risks

Maxar is noncommercial. DINS derivative/training/publication rights, trained weights and
selected third-party radar downstream rights are unresolved. County LARIAC members-only
records are excluded. Do not redistribute records/crops/photos/coordinates or deploy the
private QC mode publicly. The software repository contains code and aggregate findings.
No owner profiles, claim records or private addresses are acquired for this continuation.

The neighborhoods are selected, class/type support is unequal, accessories may lack
footprints, shadows/canopy/interior damage limit visibility, image dates differ, and event/
pre-source are confounded. Local residuals are unmeasurable for many structures. QC review
is by Codex, not independent expert truth adjudication. No demographic fairness result exists.

## External and synthetic data

xBD's official source declares CC BY-NC-SA 4.0 and requires user registration/accepted terms.
No actual release was acquired. The tested adapter fixture is generated, preserves the
four-class JDS taxonomy and unknown structure type, and never promotes rows from review.
Actual release alignment, footprint identity, common-CRS crop extents and rights need audit.

synthetic-smoke-v1 contains 70 generated colored-shape records: 40 train, 15 validation,
15 test, with fictional smoke_train/smoke_validation/smoke_test events. There is no
calibration split in the default smoke run. Every record has synthetic=true and an explicit
artificial taxonomy. It verifies code behavior only; it must not enter research metrics.
The app's separate synthetic-app-v1 demonstration has 20 fictional map/inspection examples,
ten per displayed event name; its probabilities and dollar scenarios are illustrative.

## Required next review

Data steward/source permission confirmation, expert building/label adjudication, accepted
negative/intermediate classes, event-disjoint external development and untouched LA tests.
Data/derived artifacts remain ignored; see the recovery ledger and source license matrix.
