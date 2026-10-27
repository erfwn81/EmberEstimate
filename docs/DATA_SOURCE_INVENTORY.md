# Data source inventory

Reviewed 2026-10-26. “Unknown” is an unresolved item, not permission or an observed size.
Resolutions are product-specific; image posting and sensor resolution are distinct. URLs below
are primary publishers/services. Local snapshots and hash sidecars live in ignored data/metadata/.

| Source / publisher | Purpose and suitability | Resolution / format / CRS | Dates and coverage | Access / size / risks |
|---|---|---|---|---|
| [AVIRIS-3 / NASA JPL](https://popo.jpl.nasa.gov/mmgis-aviris/?mission=LA_Fires) | Burn severity, spectral/ash context; not first building classifier | Flight-dependent, approximately 3 m; hyperspectral/derived raster; inspect flight CRS | LA fire campaign; published Eaton work uses 2024-09-05 vs 2025-01-16; Jan 11 also reported. Palisades overlap must be checked per flight | Flight portal/Earthdata; cube size unknown, can exceed pilot budget; select bands/ROI before download |
| [Sentinel-1 likely damaged areas / NASA Disasters](https://science.data.nasa.gov/disasters/data-gallery/sentinel-1-damage-assessment) | Auxiliary radar-change feature only; not verified building labels | Binary raster/GeoTIFF; exact product pixel grid/CRS not yet inspected | Jan 9 Eaton, Jan 13 Palisades, Jan 21 update; 2022–25 reference | Portal/ImageServer; bytes unknown; unvalidated, vegetation changes and temporal leakage risk |
| [OPERA DIST-HLS / NASA JPL](https://www.jpl.nasa.gov/go/opera/products/) | Vegetation/surface disturbance auxiliary; too coarse for most individual buildings | 30 m GeoTIFF; tile CRS per granule | Near-global, record since Jan 2023; both study areas nominally covered, exact clear observations pending | Earthdata; granule bytes unknown; cloud/smoke and delayed detection; do not confuse with DIST-S1 record beginning March 2026 |
| [Landsat / NASA-USGS](https://www.usgs.gov/media/images/greater-los-angeles-fires-january-2025) | Burn extent and spectral context; not individual damage inspection | Optical multispectral commonly 30 m; GeoTIFF/UTM per scene | Both fire areas; actual pre/post scene dates must be selected | USGS/Earthdata; scene bytes unknown; clouds, smoke and mixed pixels |
| [FIRMS / NASA](https://firms.modaps.eosdis.nasa.gov/mapserver/wms-info/) | Active-fire proximity/time context; not building damage | VIIRS 375 m; MODIS nominal 1 km; CSV/vector/services | January 2025 archive must be selected for both fires | Archive/API; key may be required; bounded spatial/time queries; hotspots are not perimeters or inspection labels |
| [NOAA NGS California ERI](https://www.fisheries.noaa.gov/inport/item/74399) | Post-fire primary-image candidate; building suitability awaits pixel inspection | RGB GeoTIFF; exact GSD/CRS unverified | Catalog says Jan 27, 2025; S3 prefix and filenames say Jan 28. Regional bounds encompass both fires; tile coverage pending | [S3](https://noaa-eri-pds.s3.amazonaws.com/?list-type=2&prefix=2025_California_Fires/); first 8 listed objects 22.6 MB–1.33 GB each. Do not batch-download region; resolve date discrepancy |
| [Maxar LA open event](https://maxar-opendata.s3.amazonaws.com/events/WildFires-LosAngeles-Jan-2025/collection.json) | Concrete pre/post building imagery candidate | RGB COG visual output 0.30517578125 m, EPSG:32611 for pilot; sensor GSD pre 0.36 m/post 0.42 m | Catalog spans Dec 14, 2024–Jan 20, 2025; both event regions. Selected Eaton tile captures Jan 1 18:29:58Z and Jan 10 18:35:08Z | STAC/HTTPS range reads; selected visual objects 101,257,686 and 84,749,633 bytes. NC restriction, viewpoint/early post-fire timing; non-data portions of tiles must be masked |
| [NAIP / USDA, USGS distributor](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-aerial-photography-national-agriculture-imagery-program-naip) | Public pre-fire aerial alternative, potentially suitable for buildings | 0.6 m standard since 2018 with 0.3 m option; RGB/NIR GeoTIFF/JP2; product-specific CRS | Corrected spatial query finds Eaton May 8, 2024 tile; Palisades date still unverified | [USDA service](https://apps.geo.fpac.usda.gov/geo-imagery/rest/services/naip/conus_naip/ImageServer); bytes unknown. Never use latest mosaic without locking acquisition date |
| [CAL FIRE DINS Eaton public view](https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/DINS_2025_Eaton_Public_View/FeatureServer/0) | Official inspection damage and structure type; points, not footprints | ArcGIS JSON, EPSG:3857 native; query can request UTM | January 2025 Eaton; live query found 18,428 records | Bounded REST queries; layer metadata 54,356 bytes. Aggregate counts below. Terms provide disclaimer; explicit redistribution grant not established |
| [CAL FIRE DINS Palisades public view](https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/DINS_2025_Palisades_Public_View/FeatureServer/0) | Official labels and structure type | ArcGIS JSON, EPSG:3857 native | January 2025 Palisades; live query found 12,081 records | Bounded REST; same terms uncertainty. Do not interchange Eaton/Palisades counts |
| [LA County damage data](https://recovery.lacounty.gov/2025/01/17/damage-inspectors-bring-urgently-needed-info-to-public/) | Official county inspection context; inspect linked DINS layers | Point records/maps; exact independent layer schema not confirmed | Eaton and Palisades recovery portals | County portal/ArcGIS. Do not count a county mirror of DINS as an independent label dataset; separate rights/photos review |
| [FEMA damage assessment](https://gis-fema.hub.arcgis.com/) | Potential additional assessment, not yet a verified LA building-label source | Unknown | Specific public January 2025 structure-label release not established | Unresolved; do not substitute assistance/claims aggregates for inspections |
| [xBD / xView2, CMU SEI](https://www.sei.cmu.edu/projects/xview-2-challenge/) | External pretraining/benchmark, not January 2025 LA truth | Paired high-resolution imagery, building polygons and damage labels; source/item-specific resolution | Historical multi-disaster events; choose wildfire events by metadata | [Dataset](https://xview2.org/dataset) requires interactive access; exact accepted terms/download manifest unverified. Do not download full corpus; combined archives may exceed 10 GB |
| [Microsoft US Building Footprints](https://github.com/microsoft/USBuildingFootprints) | Alternate polygons; no verified inspection damage | GeoJSON longitude/latitude; not a raster | Imagery vintage varies, some old; California-wide release | ODbL; California uncompressed 3.35 GiB, 11,542,912 footprints per publisher. Prefer spatial subset; temporal errors and accessory omissions |
| [USA Structures / ORNL-FEMA](https://www.arcgis.com/home/item.html?id=2860c43fb92b46638ea56b0edf477267) | Primary pilot footprint candidate with occupancy | Polygon FeatureServer; native CRS must be read; pilot requested EPSG:32611 | Published catalog currency Nov 2023; exact building imagery dates vary | [Service](https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0); CC BY 4.0. Small spatial query; no addresses requested. Missing small buildings, stale/merged polygons |
| [National Structure Inventory / USACE](https://www.hec.usace.army.mil/confluence/nsi/technicalreferences/2022/technical-documentation) | Modeled occupancy/area/value auxiliary; not inspection truth or authoritative polygons | Point GeoJSON/GeoPackage; API version must be pinned | 2022 base vs 2026 documentation are distinct vintages; nominal national coverage | [API guide](https://www.hec.usace.army.mil/confluence/nsi/technicalreferences/2026/api-reference-guide); bbox/counties, size unknown. Confirm terms, price year, depreciation and accessory treatment |
| [LA County assessor/parcel data](https://www.arcgis.com/sharing/rest/content/items/70d93266f45a4080a97b285a471493cd/info/metadata/metadata.xml?format=default&output=html) | Floor area, occupancy, year and parcel association; assessed values are not replacement cost | Table/parcel polygons; CRS of chosen geometry layer pending | Rolls 2021–25 in inspected metadata; both areas nominally covered | REST or bulk ZIP, bytes unknown; verify terms, avoid bulk and owner fields. Parcel-to-building one-to-many ambiguity |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Secondary footprint/occupancy fallback | Vector polygons, WGS84 | Versioned local coverage, completeness unverified | ODbL and contributor attribution; query bounded area, keep vintage. Not damage truth |

## Directly queried DINS summaries

Non-geometric group counts, 2026-10-26; live services can change. Query `count(OBJECTID)`
grouped by `DAMAGE,STRUCTURETYPE`, no record identifiers/addresses returned in these summaries.
Neither aggregate response indicated transfer truncation. An independent count-only check
should accompany the final frozen dataset. These are records, not necessarily unique buildings.

| Original damage category | Eaton | Palisades |
|---|---:|---:|
| No Damage | 7,893 | 4,261 |
| Affected (1-9%) | 858 | 732 |
| Minor (10-25%) | 148 | 171 |
| Major (26-50%) | 70 | 72 |
| Destroyed (>50%) | 9,419 | 6,845 |
| Inaccessible | 40 | 0 |
| Total | 18,428 | 12,081 |

The grouped queries found zero null STRUCTURETYPE values. No missing DAMAGE group appeared.
This is not a full null/duplicate/geometry/photo audit. DINS class support is extremely uneven;
minor/major estimates will have small evaluation samples after event holdout.

## Access anomalies

Flight-date context is supported by the NASA/JPL authors' [2026 account of the response](https://doi.org/10.1029/2025AV002092).
These reported dates are not substitutes for inspecting a selected flight granule.

- Initial shell network restrictions prevented GitHub access; network permission resolved it.
- NOAA web fetch timed out, but official ISO XML and public S3 listings were retrieved.
- Maxar event JSON uses binary/octet-stream; the metadata tool now accepts such responses
  only after parsing a JSON object. Actual binary imagery remains rejected by that tool.
- Initial USDA query with a comma envelope returned geographically incorrect records. It is
  invalid evidence. A JSON envelope with explicit CRS/spatial relation returned local 2024 tiles.
- The first 100-record DINS pilot query was truncated; a smaller explicit extent is required.
- The first USA Structures spatial request timed out; retries and final outcome belong in QC.
  The working indexed query uses `STATE_FIPS='06'`; `PROP_ST='CA'` returned zero because the
  service stores full state names. A state-code probe prevented a false missing-coverage finding.
- County [Buildings_2023_with_DINS](https://services.arcgis.com/RmCCgQtiZLDCtblq/arcgis/rest/services/Buildings_2023_with_DINS/FeatureServer)
  already joins 2023 LARIAC outlines to Jan 27, 2025 inspections. This is a promising alternative
  requiring join/terms audit, not an independent label source. Credits include EagleView/Pictometry;
  do not assume a public service licenses underlying imagery. No records downloaded.
- Microsoft [GlobalMLBuildingFootprints](https://github.com/microsoft/GlobalMLBuildingFootprints)
  is a separate current release under CDLA Permissive 2.0, distinct from the ODbL US release
  listed above. Version, vintage and local coverage must be pinned if substituted; not downloaded.

## Phase 2 actual selected inputs

The local QC snapshot now contains 50 Eaton and 107 central Palisades inspection records, with
53 and 96 input footprint polygons respectively. Grouped DINS totals were verified against
independent count-only endpoints: 18,428 Eaton and 12,081 Palisades. Full original-type/class
cross-tables are in PHASE2_COUNTS.md. Regional image/association QC applies only to pilot records;
global inspection totals must not be presented as globally matched/covered dataset counts.

Actual raster windows were ingested from Eaton Maxar Jan 1/10, Palisades Maxar Jan 14,
NOAA Jan 28 mosaics for both neighborhoods, and locked NAIP May 6/8, 2024 imagery. Native NAIP
metadata verifies 0.6 m/EPSG:26911. The selected NOAA TIFF tags establish Jan 28 for these tiles;
their tiny EPSG:4326 pixel posting is not proof of equally fine optical sensor GSD. The old
Jan 27 catalog record is retained as a metadata conflict. See PHASE2_SOURCE_COMPARISON.md.

NASA auxiliary ingestion uses the migrated `2501_sentinel1_dmg` ImageServer, dated catalog
rasters Jan 9 (Eaton) and Jan 13 (Palisades), nominal 40 m/EPSG:4326. Export nodata 255 and native
binary values are preserved. All 157 records have valid center/context values. The older
overview's Jan 13/14 prose conflict and product-specific rights remain explicit uncertainties.

The county LARIAC/DINS joined-layer metadata says **LARIAC Members only**. It is excluded;
no records were retrieved. Public service visibility did not establish permission. ORNL/FEMA
remains the actual footprint source. Full NOAA archives were not downloaded; metered raster
range reservations were 61,047,144 bytes, plus small explicitly bounded NAIP/NASA exports.

## Accelerated readiness continuation

The original QC version is unchanged. A reason-by-reason ledger covers all 146 review records;
zero automatic recoveries or new accepted examples are justified. No revised candidate freeze.
Classifier-eligible real training count remains zero despite 11 accepted identity/QC records.

The rendered official xBD page verifies CC BY-NC-SA 4.0 and registration/terms acceptance.
Actual release sizes, wildfire-only downloads and file-level alignment remain unverified
without user access. A tested adapter uses generated format fixtures only. Additional
BRIGHT and USGS building-loss primary-source options are documented in EXTERNAL_DATA_ACCESS.md;
no corpus is silently substituted or downloaded. Software uses gate D synthetic smoke tests.
No new imagery, owner/address attributes, private claims or pretrained weights were acquired.
