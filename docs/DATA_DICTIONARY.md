# Planned pilot metadata dictionary

The Phase 1 contract below is retained for history. The implemented Phase 2 schema is documented
in PHASE2_SCHEMA.md and enforced by src/emberestimate/schema.py. A local 157-record QC snapshot
exists, with 11 accepted and 146 review records; it is not training-ready. Do not reuse inspection
OBJECTID as a universal building ID.

| Field | Type / unit | Rule |
|---|---|---|
| building_id | string | Stable project pseudonym; no street address |
| fire_id | string | Explicit event ID; never infer from nearest fire alone |
| structure_type | string | Preserve original inspection type; include unknown flag if absent |
| damage_label_original | string/null | Exact source category |
| damage_label_normalized | enum | Versioned source-aware crosswalk; unknown_review distinct |
| pre_image_path / post_image_path | local paths | Ignored files; provenance and file hashes required |
| mask_path | local path | Footprint-derived building mask; not a damage mask |
| image_source | structured source IDs | Separate pre/post publisher, sensor, product and license |
| pre_capture_date / post_capture_date | ISO UTC | Actual acquisition, not upload/catalog modification date |
| ground_sample_distance | meters | Store pre/post sensor GSD separately from resampled output pixel size |
| footprint_area | square meters | Projected geometry; not multistory floor area |
| coordinate_reference_system | EPSG/WKT | Explicit for each geometry and raster |
| alignment_quality | status + residual meters | Common CRS alone does not establish registration |
| label_source | source ID / version / record ID | Retain immutable source snapshot and terms |
| quality_flags | list of strings | Nodata, ambiguous/shared match, shadow, smoke, temporal change, unknown type |
| replacement_cost_source | structured/null | Publisher, cost basis, year, currency, method; absent in Phase 1 |
| split | enum | unassigned until event-held-out protocol fixed |
| review_status | enum | pending, accepted, rejected, needs_expert_review |
| reviewer / reviewed_at | string / timestamp | Review provenance without owner information |
| footprint_source / footprint_id | strings | Versioned polygon reference |
| registration_residual_m | float/null | Null means not measured |
| loss_lower / expected / upper | currency/null | Absent until cost assumptions and uncertainty are validated |

Phase 1 gallery IDs (`eaton-pilot-01`, etc.) are local row identifiers. Its `pre`/`post` objects
store URL, acquisition date, sensor GSD, output pixel size and object-size checks. Original DINS
damage/structure type and source footprint occupancy remain separate. `split=unassigned` prevents
these inspection examples from being mistaken for a ready training dataset.
