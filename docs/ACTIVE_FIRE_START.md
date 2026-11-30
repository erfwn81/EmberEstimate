# Active-fire forecasting — starting state and staged plan

Date: 2026-11-30. Intended for branch `codex/active-fire-forecasting-app`, created from
`phase3-palisades-dataset` at `2afaeb9`. Paper and repository evidence is in ACTIVE_FIRE_REVIEW.md.

**Status (2026-11-30, later the same day): Stages 1–5 are complete.** The user fixed the fire
roles (Palisades development, Eaton test) and asked for every stage in one pass. Results:
ACTIVE_FIRE_RESULTS.md. Protocol: revision 3 + amendment 1. Decisions: D034–D036.

## 1. Verified starting state

| Item | State |
|---|---|
| `main` (local) | `3fb3723`, 7 commits ahead of `origin/main` (`76062b9`). It has two uncommitted edits (`docs/DECISIONS.md` +73 lines, `docs/PROJECT_STATUS.md` +53) and untracked files (`docs/RESEARCH_ROADMAP_2026-11-29.md`, `output/`, `papers to read/`). These belong to the user and were left untouched |
| `phase3-palisades-dataset` | `2afaeb9`, pushed; PR erfwn81/EmberEstimate#1 is open and unmerged. It is the base of this branch |
| `origin/codex/research-reading-guide-2026-11-29` | `8353906`, branched from the **old** `origin/main`. A direct diff against Phase 3 shows ~7,700 deletions because that branch lacks the Phase 2/3 code. **Never merge it.** Its eight documentation files are copied in with a per-file checkout instead |
| Study-guide PDF | SHA-256 `610fc0dd…cf567d`, which matches the hash recorded on the reading branch |
| Decision numbers | The reading work (uncommitted, in the main checkout) uses D021–D026. **Phase 3 already uses D021–D026** (source pairing, QC tiers, coarse alignment, exclusions and blocks, final model, Eaton). The reading decisions are renumbered **D027–D032** here, and this branch's own decision is D033 |

### Reusable Phase 3 assets

- **DINS universe.** Palisades has 12,081 records and Eaton 18,428 (18,205 in the `uniform_naip` variant). Each record carries a footprint polygon (`footprint_wkt`, EPSG:32611), the DINS `OBJECTID` (`inspection_source_id`), structure type, damage label and imagery block. Local and git-ignored under `data/phase3/`.
- **Privacy-minimal DINS snapshot.** `dins_all.geojson` keeps only `DAMAGE`, `OBJECTID` and `STRUCTURETYPE`. It has **no date or time field**, and the public DINS service offers only incident and inspection dates anyway, not when each building was damaged.
- **Code.** The ArcGIS pager (`emberestimate.arcgis`, needed for WFIGS perimeters and similar services), the block and split utilities, the schema validation and manifest pattern, and the Streamlit app with the loopback guard for private data (`app_real.py`).
- **Practice.** Memory-capped heavy jobs, run one at a time.

### Not reusable as forecast-time input

The Phase 3 classifiers read post-fire imagery captured 2025-01-15/16 (Palisades) and 2025-01-10/14 (Eaton), after most destruction. Their outputs are outcome labels, not observations available during the fire.

## 2. The question to answer first

> At a forecast time *t* during a fire, among residential buildings **not yet inside the
> fire area known at *t***, does information available at *t* (fire position, spread
> direction, forecast wind) rank and estimate eventual destruction better than a model
> using pre-fire conditions alone, at a stated lead time? Does the gain hold on a fire the
> model was never tuned on?

The target is DINS Destroyed vs not, i.e. the final outcome. Ignition time is **not** a target because no building-level timing data exist for Palisades or Eaton.

## 3. Fire roles — decide before any result is seen

| Option | Development (tuning) | Final test | Problem |
|---|---|---|---|
| A (recommended) | Palisades, spatial-block CV | Eaton, scored **once** | Phase 3 already looked at Eaton labels, though for imagery and not for forecasting. State this openly; it is "used once", not "never seen" |
| B | Palisades + Eaton | A third fire (CAL FIRE DINS for an older event with timing data, e.g. Camp 2018) | More work to build forecast-time inputs for a historical fire; Berkeley's CSVs have no license |
| C | Palisades only | None (within-fire blocks) | No transfer claim possible |

## 4. Staged plan (each stage has a gate; stop and report at each gate)

**Stage 1 — static baseline on Palisades (no new fire data).**
- Join the Farajpoor feature table to our 12,081 records, using `OBJECTID` with a nearest-point fallback, and record match rates.
- Drop the assessor value field unless it is kept local and justified.
- Reproduce the logistic and XGBoost results under our blocks, with the 0.75 ± 0.06 spatial AUC as the reference.
- Baselines: B0 prevalence, B1 static logistic, B1x static XGBoost.
- Gate: match rate ≥ 95%; our spatial AUC within the reported range. Otherwise explain the difference before going on.

**Stage 2 — timing-data audit (desk work, small downloads only).**
- For Palisades and Eaton, list which sources have time stamps and when each was **actually available**: NIFC/WFIGS perimeter history, NIROPS infrared perimeters, FIRMS VIIRS/MODIS active-fire points (with acquisition and publication times), GOES-18 fire detection, archived HRRR forecasts, RAWS observations.
- Build forecast issue times (e.g. every 3 h for the first 48 h) and define for each time the "already-in-fire" set and the "still at risk" set.
- Gate: at least two issue times where the at-risk set contains a meaningful number of buildings that were later destroyed. If not, the dynamic study is not feasible for these fires; report that and stop.

**Stage 3 — dynamic features and comparison.**
- Features: distance to the nearest active-fire detection or perimeter at *t*; bearing relative to forecast wind; spread rate in the last few hours; counts of detections upwind within 1–2 km (an ember-exposure proxy).
- Models: B2 distance + wind (logistic), B3 static + dynamic (logistic), B4 XGBoost.
- Metrics by lead time on the at-risk set: ROC-AUC, PR-AUC, Recall@10% (comparable to WUI-CAST), Brier score and calibration slope, all with block-bootstrap CIs.
- Gate: report whatever comes out, including no gain.

**Stage 4 — protocol revision 3, then the single held-out test.**
- Write the revision (target, at-risk rule, roles, metrics, thresholds) *before* scoring the test fire. Score it once.

**Stage 5 — app page.**
- A local-only "forecast replay" page: choose an issue time, then show the fire position, the at-risk buildings ranked by risk, and the realised outcome. Build it only after Stage 3 has results.

Later, optional: a WUI-CAST-style propagation and assimilation model, once a fire with timed building observations is available.

## 5. Constraints carried over

- No AI attribution in commits or PRs.
- Data, predictions, imagery and weights stay git-ignored.
- No addresses or owner information.
- Extra downloads are limited to 10 GB without approval.
- No accounts, agreements, purchases or paid cloud.
- No changes to NVIDIA drivers, global CUDA or the WRF-SFIRE repository.
- Push only this feature branch, open the PR as a draft, never merge.
- App modes that show private data run on localhost only.
- Heavy jobs run under `systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G`, one at a time.

## 6. Decision entries (added to DECISIONS.md)

- **D027–D032.** The user's reading-work decisions D021–D026 (roadmap; local reading collection; reading-branch publication; five-paper shortlist; PDF study guide; study-guide publication), with the same text and renumbered because Phase 3 holds D021–D026.
- **D033: Start the active-fire branch from Phase 3 with a staged, gated plan.**
  - Base the branch on `phase3-palisades-dataset` (`2afaeb9`). Bring in the reading-branch documentation file by file and never merge that branch.
  - The target is eventual DINS destruction given information known at *t*, scored on buildings outside the fire area known at *t*.
  - Fire roles (Section 3) must be fixed before Stage 3 results are seen.
  - This is a plan, not a protocol change. No experiment has run, and protocol revision 2 still governs Phase 3.
