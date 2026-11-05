# Data card

## Phase 3 versions (2026-11-05)

All local and git-ignored (`data/phase3/`); only code, counts and checksums are in Git.

| version | event | records | variants | split | role |
|---|---|---|---|---|---|
| `emberestimate-palisades-v0.2` | Palisades | 12,081 DINS | uniform_naip, ge01_post (12,081 each), maxar_pre (1,747) | 500 m cells | pre-D024 freeze, kept unchanged |
| `emberestimate-palisades-v0.3` | Palisades | 12,081 DINS | same crops (hard-linked) | 937.5 m blocks | training / validation / test (D024) |
| `emberestimate-eaton-v0.1` | Eaton | 18,428 DINS (18,205 cropped, 223 without post imagery listed) | uniform_naip, ge01_post (18,205), maxar_pre (12,241) | 937.5 m blocks | cross-event evaluation only |

- **Labels**: DINS `DAMAGE` strings unchanged (No Damage, Affected, Minor, Major, Destroyed;
  Eaton also 40 Inaccessible, never scored). Derived `y_binary` (destroyed vs not) and
  `y_3class` (no_damage / damaged / destroyed). Only OBJECTID, DAMAGE, STRUCTURETYPE and
  geometry are stored; no addresses, owners or parcel numbers.
- **Imagery**: pre NAIP 2024 (0.6 m, upsampled to 0.305 m) for every building; Maxar pre
  (Palisades WV03 2024-12-21; Eaton WV03 2025-01-01) where available. Post Maxar WV03
  (Palisades 2025-01-15, Eaton 2025-01-14) with GE01 gap fill. Maxar Open Data is **CC BY-NC
  4.0: noncommercial research only, with attribution**.
- **Footprints**: ORNL/FEMA USA Structures (CC BY 4.0); Microsoft ML footprints (ODbL) only
  as flagged fallback; a fixed 15 m square when none matches (tier review).
- **Crops**: 224 × 224 px at 0.305 m, centred on the footprint centroid in post coordinates;
  pre shifted by block coarse alignment; pre histogram-matched to post per block; `.npz` with
  pre, raw pre, post, mask and validity; JSON sidecar per record; SHA-256 in manifests.
- **Tiers** (D022–D024): tier_A (clean association, confident block-consistent alignment,
  nodata ≤ 5%), tier_B (any footprint but missing, nodata ≤ 20%), review (everything else,
  including sheds, motor/mobile homes and footprints < 60 m²). Gates G1–G4 pass for v0.3
  and Eaton (PHASE3_COUNTS.md).
- **Splits** (v0.3): train 5,469 / val 1,130 / test 2,668 tier_A + tier_B buildings; blocks
  touching the Maxar-pre zone are test; 387 buildings within 50 m of another split excluded.
- **Known issues**: DINS points sometimes match a neighbouring structure (label audit);
  footprints may be offset, merged or under canopy; NAIP is May 2024 (season and resolution
  differ from Maxar); registration below ~1 m is unmeasurable for most blocks (diagnostic
  only); class support is unequal (damaged ≈ 7–8%); accessory structures are excluded.
- **Rights**: DINS reuse, derivative and ML-training terms remain unconfirmed; no record,
  crop, label map or prediction is published. See DATA_LICENSES.md.

## Phase 2 pilot (historical)

### Versions and eligibility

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
