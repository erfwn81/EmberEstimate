# Phase 2 delivery and completion-gate audit

Verified 2026-10-26, America/Los_Angeles. Scope: the user's Phase 2 brief only.

Phase 2's feasibility, implementation, QC and documentation deliverables are complete. The
versioned pilot includes explicitly unresolved records, as the brief requires. It is not a
training-ready or permission-cleared dataset. No model has been trained, no Phase 2 changes
have been pushed, and the separate WRF-SFIRE repository has not been modified.

## Completion gate

The brief requires that Palisades feasibility be tested, uncertain associations remain flagged,
rights be documented without inferred permission, and review/rejected records be retained. It
does not require every record to be accepted, balanced classes, resolved permissions, or a
minimum number of accepted Palisades examples. Those are additional prerequisites for useful
model development. The earlier status conflated these prerequisites with Phase 2 completion;
this audit corrects that interpretation without changing the frozen data or relaxing QC.

| Required gate | Evidence and practical limit |
|---|---|
| Registration residuals measured | Regional held-out RMS for both events; local measurements for 48/50 Eaton and 6/107 Palisades. Nineteen of the original 20 Eaton feasibility examples are measured; one remains explicitly unmeasurable. Methods, fixed thresholds, figures and controlled-shift tests exist. No invented residual fills an unmeasurable case. |
| Association rules implemented | Inside/near/multiple/shared/overlapping/merged/invalid/stale/missing/accessory/unknown cases and explicit reasons; no ambiguous nearest match. Geometry and ambiguity tests pass. |
| Uncertainty retained | All 157 inspection records remain; 146 are review cases. No Palisades record is accepted. |
| Eaton and Palisades feasibility tested | Actual pre/post pairs, footprint candidates, official labels, structure types, crop checks and galleries for both events. Palisades local registration limits acceptance. |
| Damage and structure availability documented | Pilot and full-event original-label/type tables in PHASE2_COUNTS.md. No major examples and only two minor examples in this selected pilot. |
| Actual imagery comparison | Bounded Maxar, NOAA and NAIP pixels inspected for both events; dates, posting/GSD, CRS, nodata, visibility, rights and suitability in PHASE2_SOURCE_COMPARISON.md. |
| NASA product ingested | NASA-hosted processed Sentinel-1 radar context, selected raster IDs 1 and 2, source dates January 9/13, nominal 40 m; native-cell and 60 m features for all 157 records. Not building-level ground truth. |
| Rights documented | Eight-use matrix in DATA_LICENSES.md; DINS and third-party NASA downstream rights unresolved, Maxar noncommercial, members-only county join excluded. No restricted data in Git. |
| Metadata validation passes | Independent manifest/record/asset checksums and schema validation: 157 records, zero structural errors, 146 quality-flagged cases. Accepted records have no blocking QC issues. |
| Event-aware evaluation plan | PHASE2_EVALUATION_PLAN.md recommends external wildfire development data and event-disjoint LA evaluation; no random neighboring-building split or class merging. No training. |
| GPU diagnosed or blocker carried | Host RTX 4070 works, driver/modules agree; sandbox NVML access caused the original failure. PyTorch is absent, so its CUDA runtime remains untested. |
| Versioned manifest created | Local emberestimate-pilot-v0.1, schema 1.0.0, UTC creation time, source/implementation hashes, counts, rights and limitations. Frozen data remain unchanged. |
| Tests pass | 32 pytest tests plus four subtests, Ruff, frozen validation and exact reproduction of both regional diagnostics after the fallback fix. One non-failing Affine pending-deprecation warning. |
| Status accurate | PROJECT_STATUS.md, this report and the manifest explicitly distinguish the QC pilot from future training and publication eligibility. |

## Exact pilot counts

| Event | Total | Accepted | Review | Rejected |
|---|---:|---:|---:|---:|
| Eaton | 50 | 11 | 39 | 0 |
| Palisades | 107 | 0 | 107 | 0 |
| Total | 157 | 11 | 146 | 0 |

All accepted records are Eaton residential/destroyed examples. These selected neighborhoods
are not a prevalence sample and do not support a five-class classifier.

| Original damage category / normalized category | Eaton | Palisades | Total |
|---|---:|---:|---:|
| No Damage / no_visible_damage | 1 | 85 | 86 |
| Affected / affected | 2 | 5 | 7 |
| Minor / minor | 0 | 2 | 2 |
| Major / major | 0 | 0 | 0 |
| Destroyed / destroyed | 47 | 15 | 62 |
| Unknown | 0 | 0 | 0 |

The source's complete original labels and source-specific definitions remain in each record;
the abbreviated display labels above do not replace them. “No damage” is an inspection
category, not independent verification of image-visible absence of damage.

| Original structure type | Eaton | Palisades | Total |
|---|---:|---:|---:|
| Single Family Residence Single Story | 23 | 10 | 33 |
| Single Family Residence Multi Story | 13 | 64 | 77 |
| Utility Misc Structure | 14 | 26 | 40 |
| School | 0 | 7 | 7 |

## Alignment and source recommendation

| Event | Regional RMS before → after (pixels) | Before → after (meters) | Local measured |
|---|---|---|---|
| Eaton | 9.005 → 1.717 | 2.748 → 0.524 | 48/50 |
| Palisades | 1.804 → 0.703 | 1.082 → 0.422 | 6/107 |

Relative held-out correspondence RMS is not absolute geolocation accuracy. Stable references
are spatially correlated; regional success must not be propagated to unmeasured houses.
Eaton's regional result is review under the fixed pixel/meter thresholds; Palisades' regional
result passes, but its six locally measured records have other QC issues.

Retain Maxar January 1/10, 2025 for the current Eaton research pilot. For central Palisades,
retain NAIP May 6, 2024 pre-fire and Maxar January 14, 2025 post-fire with unresolved local
alignment flags. NOAA January 28 is a useful actually inspected alternative, especially when
future use rights matter, but it has not produced an accepted replacement Palisades pilot.
Its selected file/flight evidence supports January 28; the January 27 catalog discrepancy and
unverified per-pixel exposure time remain documented. Output posting is not optical GSD.

## Additional Palisades trials

These exploratory trials do not change v0.1 or production thresholds. Two visually traced
residential road corridors were added temporarily. A local-contrast transform was also tried
to account for May/January appearance differences. Numbers below are exploratory, not an
unbiased method comparison or evidence that the smallest RMS is the best method.

| Trial | Regional held-out RMS (m) | Held-out ties | Local measurements on 85 footprint-associated records | Newly qualified records |
|---|---:|---:|---|---:|
| Additional roads, raw Maxar post | 1.059 | 14 | 3 accept, 82 unmeasurable | 0 |
| Additional roads, NOAA post | 1.251 | 13 | 2 accept, 1 review, 82 unmeasurable | 0 |
| Maxar, blurred post | 1.284 | 15 | 2 accept, 1 review, 82 unmeasurable | 0 |
| Maxar, histogram equalization | 1.071 | 17 | 2 accept, 1 review, 82 unmeasurable | 0 |
| Maxar, CLAHE | 0.995 | 18 | 3 accept, 82 unmeasurable | 0 |
| Maxar, local contrast | 0.320 | 16 | 3 accept, 82 unmeasurable | 0 |

The 22 missing-footprint records were outside this trial's denominator and remain in v0.1.
The trials did not establish sufficient stable local references for the residential records.
The lower regional RMS from local contrast does not justify adopting it or widening the
120 m neighborhood simply to accept more records.

An exploratory corner/NCC tool then excluded the field and proposed five widely spaced
points for visual audit. None was approved as a reliable stationary ground control:

| Proposal | Visual audit observation |
|---|---|
| C01 | Center falls on a roof/roof edge; height/parallax reference rather than stable pavement. |
| C02 | Parking-area appearance includes vehicles and changed shadows; no unique stationary center landmark verified. |
| C03 | Roof/structure appearance differs markedly after the event; not stable ground. |
| C04 | Tree/shadow dominates the proposed center and surrounding patch. |
| C05 | Verge/tree/shadow near a road junction; the proposed center is not a verified corresponding curb corner. |

The proposals have NCC scores only 0.650–0.696 and are explicitly unapproved. A candidate
center outside footprint buffers does not ensure its full image patch contains stable ground.
No official damage label was changed using this audit. This was Codex visual QC, not survey
control measurement or expert damage adjudication.

Reproduce the audit from the repository root using a fresh output directory:

```bash
.venv/bin/python scripts/audit_control_points.py --output outputs/phase2/new-control-audit
```

Inputs are existing local cached imagery and footprints; no network download is needed. The
output records image/config/footprint hashes, exploratory thresholds, proposed coordinates,
unapproved state and paired enlarged PNGs. The dataset builder/freeze never consumes it.
Local trial evidence is under outputs/phase2/continuation/. Source pixels stay out of Git.

The audit also found and fixed an early return that skipped NCC/LK fallbacks when SIFT found
no descriptors. A controlled-shift regression test now covers that case. Both real-event
regional reports reproduce exactly after the fix. The frozen implementation copy is retained
with all 24 recorded implementation hashes verified; it records the version that made v0.1.

## Rights, hardware, delivery and next action

Maxar CC-BY-NC-4.0 limits commercial use. DINS derivative/training/publication rights and
third-party NASA-hosted radar downstream rights remain unresolved. NASA hosting alone is
not a permission grant. NOAA/NAIP have more permissive documented terms, but a combined
dataset inherits all applicable source constraints. No public dataset, trained weights or
commercial demonstration is authorized by this snapshot.

Read-only host diagnostics: RTX 4070, 12,282 MiB, NVIDIA driver 595.91.07, driver-reported CUDA
capability 13.2. Loaded modules and installed driver agree. PyTorch version, CUDA build and
torch.cuda.is_available() are unavailable because PyTorch is not installed. No driver action
or reboot is indicated by the observed evidence.

Code and documentation are committed locally on main; origin/main is unchanged. Phase 2 CI
has not run on GitHub because pushing is prohibited. Raw and derived data remain ignored.
Local snapshot: data/processed/emberestimate-pilot-v0.1. Its unchanged manifest checksum is:

`bed11b1c7988096a565445e9626c266199a5490ddffacb425f37b1cd6bc33e4d`

Recommend a **Phase 3 readiness step before any training**: independently adjudicate local
Palisades ground references and footprint identity; obtain accepted non-destroyed examples;
establish intended-use rights; verify an external wildfire development release and pre-register
an event-disjoint protocol. Keep all five canonical labels and original structure types.
There is not yet evidence for a reliable binary, three-class or five-class training dataset.
Any training requires separate Phase 3 authorization.

Run the verified local checks:

```bash
cd /home/erfan/Documents/Projects/EmberEstimate
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python scripts/validate_phase2.py data/processed/emberestimate-pilot-v0.1
```

Inspect the registration figures with your desktop image viewer:

```bash
xdg-open data/processed/emberestimate-pilot-v0.1/gallery/eaton-registration.png
xdg-open data/processed/emberestimate-pilot-v0.1/gallery/palisades-registration.png
```
