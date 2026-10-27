# Phase 2 imagery comparison and NASA ingestion

Actual local pixels were inspected, not just catalog descriptions. Region overviews, seven
building comparisons and the Palisades pre/post/mask gallery are in `outputs/phase2/` and the
local dataset. All comparison panels use a common 0.6 m display grid; no cross-source
registration is applied in those panels. Original raster headers and source hashes are retained.

| Source | Verified date and coverage | Native resolution / CRS | Observed image quality and use |
|---|---|---|---|
| Eaton Maxar pre/post | Jan 1 / Jan 10, 2025; both cover the Eaton pilot | Sensor GSD 0.36 / 0.42 m; visual posting 0.30517578125 m; EPSG:32611 | Visible roofs/debris; shadows and view-angle differences. Best continuity with Phase 1; requires measured translation |
| Palisades Maxar post | Jan 14, 2025, catalog 10400100A06B8000, grid 031311102231 | Sensor GSD 0.36 m; visual posting 0.30517578125 m, evaluated on 0.6 m grid; EPSG:32611 | Sharp roof detail, strong shadows and lean. No verified Maxar pre-fire coverage for this central neighborhood |
| Eaton NAIP pre | Locked raster IDs 24385 (May 8, 2024) / 24388 (May 6, 2024) | Native 0.6 m, four bands, EPSG:26911; RGB exported to EPSG:32611 | Valid pre-fire alternative; seasonal vegetation and softer roof detail than Maxar. Mixed date seam must be retained |
| Palisades NAIP pre | Locked raster 24370, May 6, 2024 | Native 0.6 m, EPSG:26911; RGB export EPSG:32611 | Actual pre-fire pilot source. Rooftops visible, but subtle affected/minor labels cannot be validated from roof appearance alone |
| NOAA post, both pilots | Selected tile TIFFTAG_DATETIME is Jan 28, 2025, 23:59:59 | Four-band uint8/RGBA, EPSG:4326; angular posting 6.74491475915e-7°; approximately 0.062 m east-west × 0.075 m north-south near LA | Clearer bright roof/debris detail in inspected crops; very different tone/shadows. Posting is not independently verified optical sensor GSD. Later image may include further burning, clearance or demolition |

NOAA's ISO catalog lists Jan 27, but the selected TIFF tags, Jan 28 archive path and raw flight
image IDs agree on Jan 28. Use **Jan 28 for these selected tiles**, retain the catalog conflict,
and treat 23:59:59 as a metadata day marker, not a verified exposure time. One inspected raw
flight `.geom` file reports about 0.1216 m/pixel; this is a particular raw image, not proof of
the exact sensor GSD of every mosaic pixel. The inspected NOAA tiles have no scalar nodata value;
their alpha/validity masks are used. Native NAIP raster `/info` verifies 0.6 m, avoiding the
incorrect inference that the service's finer resampled posting is sensor resolution.

Both pilots have nonempty image pairs for every retained point record. Region valid fractions,
actual local registration counts and per-building gaps are in PHASE2_COUNTS.md and the local
imagery_comparison.json. A valid region does not prove that every roof or damage category is
visible. Tree cover, deep shadow, partial coverage, building lean and subtle inspection damage
remain review reasons. Crops are aligned with padded reads so the correction does not invent
nodata borders where neighboring source pixels exist.

## Recommendation

For a future common-source, more redistributable visual study, prioritize **NAIP pre-fire +
NOAA post-fire**, subject to additional registration, date and inspection-use checks. Their
source rights are clearer than Maxar's NC restriction. This is a candidate recommendation,
not an already validated training configuration: the provisional Palisades NOAA alignment
still requires review. Preserve the actual Maxar-based pairs in the local v0.1 QC freeze.

Do not train across the current event/source split without analyzing the confound: Eaton uses
Maxar pre/post, while central Palisades uses NAIP pre/Maxar post. An event transfer would also
be an imagery-source transfer. Using a consistent source pair later would reduce this issue.
NASA auxiliary features need a separate ablation and date constraints, never treatment as labels.

## Implemented NASA context

Exact service: `https://gis.earthdata.nasa.gov/portal/rest/services/DISASTERS_202501_FIRE_CA/2501_sentinel1_dmg/ImageServer`.
The migrated service was resolved through NASA item `f8faeec910c74ef8a32f95838ddf0bdc`.
Eaton locks catalog raster 1 (`LA_damage_20250109_v0`), Palisades locks raster 2
(`LA_damage_20250113_v0`). The older overview item contains both Jan 13 and Jan 14 wording;
the record uses the **dated raster catalog's Jan 13**, and the prose conflict remains documented.
These are catalog-stated analysis dates; independent raw SAR exposure times were not verified.

The product uses Sentinel-1 coherent change analysis at nominal 40 m. Native EPSG:4326 posting
is about 0.000359326113648° in each direction; physical east-west spacing varies with latitude.
Exports preserve this posting, nearest-neighbor categories and 255 nodata. Actual windows
contain 0/1 categories. No scalar zero-to-nodata conversion was made. Fields record raster-valid
center value, valid native context-cell count and mean binary change in a 60 m buffer, with
source product and date. All 157 retained building/inspection records have valid center pixels.
These coarse, unvalidated context indicators cannot identify which individual building is damaged.

Credit ESA/Copernicus Sentinel-1, analysts Corey Scher and Jamon Van Den Hoek, and NASA Disasters.
Product-specific downstream terms are unresolved in DATA_LICENSES.md; NASA hosting does not
automatically grant NASA-led-mission CC0 to third-party analysis.

## Download audit

The NOAA full RGB/raw archives are 28.3/32.4 GB and were not downloaded. Selected NOAA tile
objects total about 3.18 GB in full; cached byte-range extraction and small locked exports were
used instead. The range ledger reserved 61,047,144 bytes across all Phase 2 raster reads. NAIP
and NASA exports add a few MB, each capped at 20 MB. Raw data and imagery are local/ignored.
