# Pilot record schema 1.0.0

Executable field requirements and validation are in `src/emberestimate/schema.py`.
The frozen record table is canonical JSON, paired with an independent checksum manifest.
Unknown/failed values remain null or explicitly flagged; never fill unavailable measurements
with zero. Original inspection categories remain alongside normalized fields.

| Fields | Type and meaning |
|---|---|
| record_id, building_id, fire_id | Strings; stable pseudonyms and explicit event; source inspection ID stays local |
| structure_type_original / normalized | Exact source string and conservative group; original stories/accessory type retained |
| damage_label_original / normalized | Exact category and source-aware five-class/unknown mapping |
| pre_image_source / post_image_source | Distinct publisher/product identities |
| pre_capture_date / post_capture_date | ISO day; actual selected acquisitions, not catalog update dates |
| pre_image_path / post_image_path / mask_path | Relative paths inside dataset; georeferenced RGB TIFFs and same-grid binary PNG |
| footprint_source, footprint_wkt, footprint_area_m2 | Source, local projected geometry and measured area; not total floor area |
| crs | EPSG:32611 for geometry and primary crops |
| gsd_pre_m / gsd_post_m | Actual source sensor/native NAIP GSD; separate output_pixel_size_m |
| alignment_error_px / alignment_error_m | Nullable held-out local relative RMS; null is unmeasurable |
| alignment_status | accept/review/reject/unmeasurable using declared thresholds |
| registration | Before/after errors, fitted shift, correction applied, local support and method |
| association_status | matched/review/unmatched/rejected |
| association_method | Exact containment or explicit near/ambiguous method; no automatic nearest selection |
| association_distance_m | Zero for containment; measured outside distance for a unique review proposal; null when unresolved |
| association_confidence | high/low/none ordinal heuristic; not a probability |
| review_reason / quality_flags | Lists of explicit reasons retained for every disposition |
| review_status | accepted/review/rejected; accepted refers to local QC only |
| nasa_product / nasa_source_date | Exact service product and dated catalog raster; underlying acquisition caveats retained |
| nasa_auxiliary_features | Native center change value, raster-valid flag and native 60 m context fraction/count |
| data_license_status | Documented-but-unresolved use state; no inferred training/publication permission |
| dataset_split | unassigned; event IDs are groups; no random neighboring-building split |
| dataset_version | emberestimate-pilot-v0.1 |
| asset_sha256 / crop_quality / mask_coverage_fraction | File integrity, actual valid fractions, flat/nodata flags and footprint coverage |
| training_eligible / publication_eligible | False for this local QC snapshot |

Validation checks identifiers, dates, original/normalized labels, geometry/area, grid/CRS agreement,
image and mask existence/shape, nodata/empty/partial crops, truncated masks, duplicates,
unresolved associations and unmeasured/unacceptable alignment. Structural errors stop a freeze;
quality problems require retained review/reject states and cannot coexist with accepted QC.
An independent validation command checks manifest, record and every asset checksum.

Manifest fields include version, schema, creation date, source versions/checksums, events,
record/class/type counts, accepted/review/rejected counts, license state, known limitations and
canonical checksum. The local freeze preserves implementation source files as well as their
hashes. Canonical sorting and fixed creation time make manifest generation deterministic.
