# Data license and publication register

Checked 2026-10-26. This register records observed terms, not legal advice or a substitute for
the actual license. Code ownership does not confer third-party dataset or model-weight rights.
No retrieved source records, raster pixels, private addresses or photos are tracked in Git.

| Source | Observed terms / evidence | Local use and publication decision |
|---|---|---|
| NOAA ERI | Official [ISO metadata](https://data.noaa.gov/waf/NOAA/nos/ngs/iso/xml/74399.xml) states CC0-1.0/no US copyright; retain catalog and mission attribution | Suitable candidate; verify tile provenance and catalog/date discrepancy before release |
| Maxar LA event | [STAC collection](https://maxar-opendata.s3.amazonaws.com/events/WildFires-LosAngeles-Jan-2025/collection.json) declares CC-BY-NC-4.0 | Local noncommercial research inspection; attribution required. Keep crops out of repository. Commercial deployment needs a compatible license; evaluate derivative/weight terms before release |
| DINS Eaton / Palisades | Item IDs `6254ba9f9c4f4b0f886f24c902c8eda3` / `c336759e45764c45861a1e62c4c5e2db`: terms field contains accuracy/liability disclaimer and CAL FIRE support contact, no explicit standardized redistribution license | Public API inspection kept local; aggregate audit published. Redistribution of records, photos and derived label datasets remains unresolved; obtain applicable terms/confirmation before publication |
| LA County inspection portals | County source context verified; independent record/photo license unverified | Do not redistribute or treat DINS mirror as independent truth |
| ORNL/FEMA USA Structures | [Catalog item](https://www.arcgis.com/home/item.html?id=2860c43fb92b46638ea56b0edf477267) text/link specify CC BY 4.0, credit ORNL and FEMA Geospatial Response Office. Badge image mentions 3.0; preserve full terms evidence | Local polygons for inspection; retain attribution and flag badge/text discrepancy before public derived data |
| Microsoft US footprints | [LICENSE-DATA](https://github.com/microsoft/USBuildingFootprints/blob/master/LICENSE-DATA): ODbL | Attribution/share-alike obligations must be assessed for merged databases; not downloaded |
| Microsoft Global ML footprints | [Current separate release](https://github.com/microsoft/GlobalMLBuildingFootprints): CDLA Permissive 2.0 | Do not conflate with ODbL US release; pin vintage/local coverage and retain applicable license if chosen; not downloaded |
| OSM | [Copyright and license](https://www.openstreetmap.org/copyright): ODbL | Same database attribution/share-alike review; not downloaded |
| NAIP | [USGS archive](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-aerial-photography-national-agriculture-imagery-program-naip) identifies public-domain imagery; verify selected tile/service terms | Candidate pre-fire source; public-domain program status does not license unrelated basemaps |
| NASA Sentinel-1 damage | [NASA product terms](https://science.data.nasa.gov/disasters/data-gallery/sentinel-1-damage-assessment) allow broad use with attribution including modified Copernicus input | Auxiliary research context; experimental/unvalidated; retain ESA/Copernicus and analyst credits |
| AVIRIS-3 | NASA data portal; per-flight/product terms not fully inspected | Metadata discovery only; preserve JPL/product attribution; verify selected granule before redistribution |
| OPERA/HLS | [JPL product page](https://www.jpl.nasa.gov/go/opera/products/) says freely available through NASA archives | Select granule/version and archive citation/terms; metadata review only |
| Landsat | NASA/USGS program; selected scene not downloaded | Verify archive terms/citation for actual scene; not yet a frozen project input |
| FIRMS | NASA service; API access/key and required acknowledgement must be retained | No key committed; archive query/acknowledgement not yet frozen |
| xBD | CMU confirms Creative Commons availability; exact accepted release/version terms not verified from interactive portal | No download/redistribution. Do not assume code license covers imagery. Resolve NC/share-alike scope before pretraining |
| NSI | USACE public documentation/API identified; release-specific use terms not yet captured | No download; confirm 2022 vs 2026 release, value-year and redistribution terms |
| Assessor/parcel | Official county metadata identified; chosen layer's complete use terms unverified | No records downloaded; do not publish owner fields or assume assessed improvement value is replacement cost |
| FEMA damage labels | No specific suitable public release verified | No acquisition |

Before releasing a dataset or checkpoint, record source/version, applicable legal terms, local
source hashes, modification details, required attribution, permitted audience and restrictions.
If permission is ambiguous, keep observations local and pause publication of that asset.
The authorized GitHub push covers project code and documentation only.
