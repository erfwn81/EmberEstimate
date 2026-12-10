# Data license and publication register

Checked 2026-10-26. This register records observed terms, not legal advice or a substitute for
the actual license. Code ownership does not confer third-party dataset or model-weight rights.
No retrieved source records, raster pixels, private addresses or photos are tracked in Git.

## Phase 2 use matrix

“Unresolved” grants no permission. Task authorization to inspect public data is separate from
source licensing. No distribution or training action is performed during this phase. Permission
for a source alone does not establish permission for a merged dataset or a labeled screenshot.

| Source | Local academic research | Example images | Raw redistribution | Derived labels | Model training | Weights | Public demo | Commercial use |
|---|---|---|---|---|---|---|---|---|
| DINS | Unresolved formal terms; bounded public inspection only | Unresolved, especially photos | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved |
| Maxar LA CC BY-NC 4.0 | NC + attribution terms | NC + attribution/modification notice; overlays separate | NC + attribution terms | Unresolved for merged labels | ML-specific scope unresolved; NC restriction retained | Unresolved | NC terms; merged-data rights unresolved | Not allowed under NC license |
| NOAA ERI CC0 | CC0 | CC0; retain provenance | CC0 | Source itself adds no copyright restriction; joined labels separate | CC0 source | Source adds no restriction; other inputs separate | CC0 source | CC0 source |
| USDA NAIP public-domain imagery | Public domain source | Public domain source | Public domain source | Joined labels separate | Public domain source | Other inputs separate | Source permits; other data separate | Public domain source |
| Selected NASA-hosted ESA/analyst radar product | Public service; credits retained; third-party terms need confirmation | Product-specific terms unresolved beyond public access | Unresolved product-specific terms | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved |
| ORNL/FEMA footprints CC BY 4.0 | Attribution | Attribution; overlays separate | Attribution | Attribution plus label-source rights | Attribution source; other inputs separate | Other inputs separate | Attribution; merged rights separate | Attribution source |
| County LARIAC/DINS joined layer | **Members only; excluded** | Not authorized | Not authorized | Not authorized | Not authorized | Not authorized | Not authorized | Not authorized |
| Other LA County layers | Unresolved per layer | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved |
| xBD | Accepted release terms unresolved; no download | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved |
| NSI | Release-specific terms unresolved; no download | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved | Unresolved |

Evidence: [CC BY-NC deed](https://creativecommons.org/licenses/by-nc/4.0/), source-specific NOAA
ISO metadata and USDA/USGS NAIP metadata; the ORNL/FEMA item links to CC BY 4.0. NASA's
[Earthdata policy](https://www.earthdata.nasa.gov/engage/open-data-services-software/data-use-policy)
explicitly distinguishes NASA-led data from third-party material. The selected radar product
uses ESA inputs and non-NASA analysts, so do not automatically assign NASA's default CC0 to it.
The NASA catalog's terms include an experimental-data disclaimer; retain that fact while marking
the product-specific downstream-use matrix unresolved. No permission confirmation was invented.

The county joined-layer item `4da742952a1a4b958218f57a53d7393e` explicitly says “LARIAC Members
only.” Only its public metadata was inspected; no feature records were retrieved or used.
This supersedes Phase 1's description of it as a possible future alternative. Do not use it
without documented membership/permission. Owner names, addresses and DINS photos are excluded.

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
| NASA Sentinel-1 damage | NASA-hosted third-party analysis; dated catalog/experimental disclaimer inspected | Phase 2 matrix supersedes the initial broad-use assumption: product-specific downstream rights unresolved; retain ESA/Copernicus and analyst credits |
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

## Accelerated-session rights audit

Accessed 2026-10-26, America/Los_Angeles. The new brief permits local noncommercial work
subject to training eligibility, but prohibits publication of unresolved data/weights. Source
rights and scientific eligibility are independent gates. The normalized decisions below use
the requested five-value vocabulary; conditions and unresolved combinations still apply.

| Source | Local research | Example crops | Raw data | Derived labels | Training | Weights | Public demo | Commercial |
|---|---|---|---|---|---|---|---|---|
| DINS | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved |
| Maxar LA CC BY-NC 4.0 | noncommercial only | noncommercial only | noncommercial only | unresolved | noncommercial only | unresolved | noncommercial only | prohibited |
| NOAA ERI | permitted | permitted | permitted | permitted | permitted | permitted | permitted | permitted |
| NAIP | permitted | permitted | permitted | permitted | permitted | permitted | permitted | permitted |
| Selected third-party NASA radar | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved |
| ORNL/FEMA footprints | permitted | permitted | permitted | permitted | permitted | unresolved | permitted | permitted |
| xBD CC BY-NC-SA 4.0 | noncommercial only | noncommercial only | noncommercial only | noncommercial only | noncommercial only | unresolved | noncommercial only | prohibited |
| NSI public release | permitted | unresolved | permitted | unresolved | unresolved | unresolved | unresolved | unresolved |
| County assessor/parcel chosen-use rights | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved | unresolved |
| County LARIAC members-only join | permission required | permission required | permission required | permission required | permission required | permission required | permission required | permission required |

“Permitted” in a single-source column does not clear merged DINS labels, unrelated overlays,
privacy obligations or downstream weights. NOAA/NAIP add no source copyright restriction to
weights; this is not a grant for the model's other inputs. ORNL attribution is required.
Do not infer that a model's weights are licensed by its training imagery license.

Official evidence and conclusions:

- [xView2 dataset](https://xview2.org/dataset), inspected in the rendered official page,
  expressly declares CC BY-NC-SA 4.0. [Signup](https://xview2.org/signup) requires email,
  password, username, country/region/city and acceptance of Rules/Terms. No account was
  created and no agreement accepted. The user must perform registration/sign-in and review
  the actual release terms. Publication of model weights remains unresolved here.
- [Official baseline README](https://github.com/DIUx-xView/xView2_baseline) identifies the
  wildfire collections santa-rosa-wildfire and socal-fire, PNG/JSON organization and paired
  transposed building annotations. Its historical challenge download estimate (~10 GB) is
  not the size of today's full release. Current archive sizes and wildfire-only downloads
  require an authenticated manifest. No external imagery or labels were acquired.
- [Maxar's selected STAC collection](https://maxar-opendata.s3.amazonaws.com/events/WildFires-LosAngeles-Jan-2025/collection.json)
  and [CC BY-NC 4.0 legal code](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en)
  support local noncommercial reproduction/adaptation with attribution. This research use
  interpretation does not resolve distribution of trained weights or merged DINS outputs.
- The existing exact DINS item terms are accuracy/liability disclaimers, not an explicit
  training/derived-label/weight publication license. No official additional grant was found
  in the inspected source documentation. Keep all such uses unresolved and local-only;
  this session does not train on DINS. Do not substitute a general California open-data
  policy for the specific release's terms.
- [NOAA ISO metadata](https://data.noaa.gov/waf/NOAA/nos/ngs/iso/xml/74399.xml),
  [USGS NAIP archive](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-aerial-photography-national-agriculture-imagery-program-naip),
  [NASA data-use policy](https://www.earthdata.nasa.gov/engage/open-data-services-software/data-use-policy)
  and the exact ORNL/FEMA item above retain the Phase 2 conclusions. NASA hosting does not
  resolve the selected third-party radar product's downstream terms.
- [NSI 2022 FAQ](https://www.hec.usace.army.mil/confluence/nsi/technicalreferences/2022/frequently-asked-questions)
  explicitly states the public version is releasable to the public and omits licensed
  private fields. Its costs are indexed to 2021 and are depreciated replacement estimates.
  [NSI 2026 FAQ](https://www.hec.usace.army.mil/confluence/nsi/technicalreferences/2026/frequently-asked-questions)
  describes approximately August 2025 costs and distinguishes replacement-new and
  depreciated values. Public access/release supports local inventory research; unrestricted
  downstream licensing of every field/model is not inferred. No NSI values are used as actual
  LA costs in this session. Private/internal endpoints are excluded.
- [LA County official Assessor](https://assessor.lacounty.gov/) and
  [official county disclaimer](https://www.propertytax.lacounty.gov/Home/Disclaimer) do
  not establish a selected parcel layer's training/redistribution grant. Owner/address
  attributes and commercial property sites are not acquired. Assessed improvement values
  would not be substituted for replacement cost.

Synthetic assets generated by this project's code are the default shareable demonstration.
Their fictional labels, probabilities and dollars must never be described as LA observations.

## Phase 3 additions (2026-11-05)

Not legal advice. Phase 3 trains and evaluates research models locally; nothing below grants
publication rights, and none of these datasets, crops, predictions or weights are in Git.

| Source / artifact | Observed terms | Phase 3 use and decision |
|---|---|---|
| DINS 2025 Palisades and Eaton public views (CAL FIRE) | Formal reuse, derivative and ML-training terms **still unconfirmed** | Labels for local research training/evaluation only; only OBJECTID, DAMAGE, STRUCTURETYPE and geometry stored; no publication of labels, crops or label-derived maps |
| Maxar Open Data, LA Wildfires 2025 (catalogs 10400100A17B5900, 10400100A0B73800, 105001004042BF00, 10400100A17E8600, 10400100A07CE400, 1050010040277300) | CC BY-NC 4.0 | Noncommercial research only, with attribution "Maxar Open Data, CC BY-NC 4.0"; imagery figures only with that attribution; model weights trained on it are treated as NC-encumbered |
| USDA NAIP 2024 (California) | Public domain | Pre-fire imagery; joined labels keep their own terms |
| ORNL/FEMA USA Structures | CC BY 4.0 | Footprints with attribution |
| Microsoft GlobalMLBuildingFootprints (2026-02-03 release) | ODbL | Fallback footprints only; share-alike obligations apply to any redistributed derived database (none is redistributed) |
| US Census TIGER/Line roads | Public domain | Acquired as an optional registration reference; not used by the final pipeline |
| torchvision ImageNet-1K weights (resnet18, efficientnet_b0, mobilenet_v3_small) | torchvision code BSD-3; ImageNet terms restrict use to noncommercial research | Initialization only; hashes in TRAINING_ENVIRONMENT.md |
| Phase 3 checkpoints, ONNX export, predictions, galleries | Inherit the most restrictive input terms (Maxar NC, DINS unresolved, ImageNet research) | Local only under outputs/; not published, not deployed |

## Phase 4 active-fire inputs (checked 2026-11-30)

| Source | Terms observed | Use here |
|---|---|---|
| GOES-18 ABI L2 FDC (NOAA Open Data on AWS) | NOAA open data, no account | Fire pixels with creation times; local only |
| VIIRS enterprise active fires, S-NPP/NOAA-20/NOAA-21 (NOAA Open Data on AWS) | NOAA open data, no account | Fire pixels with creation times; local only |
| HRRR (NOAA Open Data on AWS) | NOAA open data, no account | Forecast wind and gust, cropped; local only |
| USGS 3DEP 1/3 arc-second | Public domain | Terrain features |
| LANDFIRE LF2024 FBFM40 | Public | Wildland fuel features |
| WFIGS Interagency Perimeters | Public | Discovery times and Eaton origin; perimeters context only |
| Farajpoor & Narimani replication table | MIT code; columns derived from OSM (ODbL), DINS and assessor data | Stage 1 replication only; not redistributed |

Derived predictions inherit the unresolved DINS terms and stay local.

### Revision 4 additions (2026-12-10)

| Source | Terms observed | Use here |
|---|---|---|
| CAL FIRE DINS statewide share (`POSTFIRE_MASTER_DATA_SHARE`) | Same unresolved reuse terms as the 2025 DINS views | Labels for 2018-2024 fires; only OBJECTID, DAMAGE, STRUCTURETYPE and geometry fetched; local only |
| WFIGS Incident Locations (NIFC) | Public | Discovery time and origin point of each fire |
| GOES-16 / GOES-17 ABI L2 FDC (NOAA Open Data on AWS) | NOAA open data, no account | Fire pixels for 2018-2022 fires; local only |
| LANDFIRE LF2016 remap and LF2023 FBFM40 | Public | Wildland fuel features for 2018-2023 fires |
