# Active-fire building risk — paper and repository review

Date: 2026-11-30. Intended for branch `codex/active-fire-forecasting-app`.

Sources:
- Papers: the local copies in `papers to read/` (git-ignored PDFs).
- Code: the public GitHub repositories, read through the GitHub API (metadata, READMEs and file listings only).

No external code was run and no dataset was downloaded. All numbers are as the authors report them; none were reproduced here.

## 1. What each paper gives this project

### Core

| Paper | Task / target | Data | Validation | Key result | What to reuse | What not to copy |
|---|---|---|---|---|---|---|
| **Farajpoor & Narimani 2026** (arXiv 2608.22293), Palisades GeoAI | Eventual destruction of residential structures (DINS Destroyed vs not), one fire | 9,883 residential DINS records (56.3% destroyed), out of 12,081 accessible. 37 pre-fire predictors in 0–30 / 30–100 / 100–300 m rings: 3DEP terrain, Sentinel-2 NDVI/NDMI (2024-10-01 → 2025-01-06), Landsat LST, LANDFIRE FBFM40/CC, OSM snapshot of 2025-01-01, assessor year built and value | 5-fold cross-validation on 1 km spatial blocks, with a nested 3-fold inner GroupKFold. Imputation and scaling are fitted inside the outer training folds | XGBoost AUC 0.921 with random CV vs 0.753 with spatial CV; spatial logistic 0.756. Calibration slope 1.02 (logistic) vs 0.69 (XGBoost). Building count within 100 m is the strongest association: OR 3.74 per SD in the paper (model CI 3.27–4.27; block bootstrap 1.78–6.01). Residual Moran's I 0.48–0.55 | The **static pre-fire baseline**. Their feature table is public (MIT repo) and covers the same DINS records (12,081) and the same fire. Their gap between random and spatial CV (~0.17 AUC) is the main lesson on validation | They exclude DINS construction fields (roof, eaves, vents…) because those are recorded after the fire; keep them out. Single fire, so no transfer claim |
| **Zamanialaei et al. 2025**, California structure risk | Destroyed vs survived, five fires pooled (Tubbs, Thomas, Camp, Kincade, Glass) | ~47,742 structures, balanced by resampling. DINS hardening fields. Flame length and ember load from an ELMFIRE + HAMADA **post-fire reconstruction**. Structure separation distance (SSD) | Random stratified 80/20 split with 10-fold GridSearchCV; **no spatial or fire hold-out** | XGBoost 82% accuracy; SSD is the top feature; hardening and defensible space matter together | Feature ideas (SSD; ember exposure as a concept). The five-fire DINS tables could be a **test source for a third fire** | The random split, which gives optimistic error estimates (Roberts 2017). DINS hardening fields recorded after the fire. Reconstructed fire intensity, which would not exist at forecast time |
| **Wang et al. 2026**, WUI-CAST (preprint, under review) | Each building's state over time (Safe → Ignite → Fire → Burned), with the forecast updated as reports arrive | Camp Fire 2018: 11,854 buildings in Paradise. NIST timeline reports (Maranghides 2021) are the observations | Open-loop vs closed-loop runs of the **same** model, scored with Recall@10% and a conditional log score on buildings first reported *after* the forecast was issued | Recall@10% rose from 29.0% to 83.9% (08:30→09:00, 31 new buildings) and from 0% to 43.8% (09:00→09:30, 16 buildings). About 42 s per 5-min cycle with 100k particles on one RTX 5070 Ti | The **evaluation design**: score only buildings not yet known at issue time; use Recall@k as an operational metric; treat observations as one-sided (a report means affected, no report does not mean safe) | The authors say its probabilities are not calibrated. The observation likelihood (Table 2) is assumed, not fitted. Only two 30-minute windows, 47 scored buildings and one fire. The preprint links no code or data |

### Supporting

| Paper | Relevance |
|---|---|
| **Young et al. 2025**, Neighborhoods as fuel (Fire Technology 61:5049) | Sec. 3 separates *susceptibility* (the building itself) from *exposure* (fire and embers reaching it). Post-fire indices such as PVI use features that cannot be known before a fire. Sec. 4.1 / Table 5 lists features measurable without a site visit: roof material, siding, deck and outbuildings (assessor); roof area and complexity (imagery); distance to the nearest structure and neighbours inside defensible space (footprints); vegetation volume and slope (LiDAR/DEM); WUI class (SILVIS). Vents, eaves and windows cannot be measured remotely. Microsoft footprints have known commission and omission errors |
| **Roberts et al. 2017**, cross-validation for structured data (Ecography) | Table 1: random CV estimates interpolation error correctly only when the data have no dependence structure; structured data need blocked CV. Blocks should be at least as large as the range of **residual** autocorrelation, but not much larger, because larger blocks add extrapolation. Anisotropic blocks are worth considering, ideally one fold per block; buffered leave-one-out is an alternative. This applies to us in two ways: space (blocks within a fire) and fire (holding out a whole fire) |
| Cohen 2000 | Home ignition zone: flames must be within ~10–40 m to ignite a wall by radiant heat. This is the physical reason the 0–30 / 30–100 m rings matter |
| Syphard & Keeley 2019 | 40,000+ DINS records from 2013–2018. Enclosed eaves, vent screens and multi-pane windows are associated with survival; each variable explains little deviance; firefighting matters in some regions. This is another confounder we cannot observe |
| Syphard et al. 2012 | Housing arrangement and location drive loss more than fuels do; loss is highest at low to intermediate density. This contrasts with the dense-area Palisades result and is a reason static effects may not transfer between fires |
| Maranghides et al. 2021 (NIST TN 2135) | Camp Fire timeline built from more than 2,200 observations. It is the only building-level dataset with times in the reading set, and WUI-CAST is built on it |
| Finney 1998/2004, FARSITE | Spread at perimeter scale (Rothermel + Huygens). It gives the position of the fire front, not building outcomes |
| Mandel et al. 2011, WRF-SFIRE | Coupled atmosphere–fire model. Out of scope for this branch, since the repository rules forbid WRF-SFIRE changes |
| Shi et al. 2025, Fire-EnSF (preprint) | Assimilates VIIRS-derived perimeters into FARSITE every half day, on four California fires from 2016–2020. Code is public (MIT). Works at perimeter level, not building level |
| Gupta et al. 2019, xBD | Damage labels from post-event imagery. Relevant to Phase 3, not to forecast-time features |
| Guo et al. 2017, calibration | Temperature scaling. Needed if the forecast reports probabilities rather than ranks |
| Jain et al. 2020, ML in wildfire review | Context: none of the reviewed work forecasts building destruction during a fire with evaluation on a held-out fire |

## 2. Repositories (inspected 2026-11-30, not executed)

| Repository | Last commit | License | What it contains | Use for this branch |
|---|---|---|---|---|
| [MohammadrezaNarimaniUCDavis/Palisades_Urban_Wildfire_GeoAI](https://github.com/MohammadrezaNarimaniUCDavis/Palisades_Urban_Wildfire_GeoAI) | `c7515c0f53` (2026-09-02) | MIT for the code; inputs keep their source terms (OSM ODbL, Copernicus, CAL FIRE) | The full pipeline: `src/data/01–06` (DINS, WFIGS perimeter, GEE rasters, LANDFIRE, OSM, census), `src/features/20_extract_predictors.py` and `src/analysis/31_fit_models.py`. It **ships** `data/derived/structure_features.parquet` (~5.0 MB) with predictors and outcome, plus OOF predictions. `predictor_sets.py` separates pre-fire from impact variables and includes a leakage test | Static baseline B1 without rebuilding any rasters. It needs a join to our records, either DINS `OBJECTID` → our `inspection_source_id` or nearest point. The README headline OR (4.12, CI 3.60–4.72) differs from the arXiv text (3.74); cite the paper version and record which one was used |
| Zenodo 10.5281/zenodo.22061862 | — | CC BY 4.0 | Derived data (66.8 MB) and raw rasters (298.4 MB) | Only needed if the GitHub table is not enough |
| [berkeley-firelab/DINS_data_analysis](https://github.com/berkeley-firelab/DINS_data_analysis) | `c489e35d59` (2025-07-30) | **none stated** | `data/WUI_fires/{Camp,Glass,Kincade,Thomas,Tubbs}_original.csv`, `dins_2017_2022.csv` (13.6 MB) and grid-search training code | A possible source for a third test fire, but it has no license. Ask the authors, or use CAL FIRE's own DINS service instead |
| [Song-Platelet/Fire-EnSF](https://github.com/Song-Platelet/Fire-EnSF) | `7db9b6b4f7` (2026-11-16) | MIT | Runs FARSITE from Python through subprocess; EnKF and EnSF filters; a VIIRS perimeter dataset on figshare covering 2012–2020 | Reference for perimeter assimilation. The VIIRS perimeter dataset stops in 2020, so it has no 2025 fires |
| [lautenberger/elmfire](https://github.com/lautenberger/elmfire) | `f4927b7ce6` (2026-10-22) | Source-available with a **Commons Clause**, plus a separate commercial license | The level-set spread model Zamanialaei used | Not needed for the first stages |
| [MariosGalanis/DamageMap](https://github.com/MariosGalanis/DamageMap) | `257702a945` (2021-12-29) | CC BY-NC-SA 4.0 | Notebooks for a post-fire damage classifier | Relevant to Phase 3 only |
| [DIUx-xView/xView2_baseline](https://github.com/DIUx-xView/xView2_baseline) | `821d9f8b92` (2020-07-29) | BSD-3 (CMU) | Baseline xBD localization and classification | Relevant to Phase 3 only |
| WUI-CAST | — | — | The preprint has no code or data statement, and a GitHub search finds no repository | It could only be reimplemented from the paper; ask the authors |

## 3. Conclusions for the forecasting study

1. **Target.** DINS records the *final* outcome, inspected after the fire, with no damage time. The defensible target is "eventually destroyed, given what was known at time *t*". Building ignition time cannot be learned from DINS. In this reading set, only the Camp Fire (NIST) has timed building observations.
2. **Who counts at time *t*.** Buildings already inside the fire area known at *t* may already be lost, so including them inflates skill. Score only the buildings still outside the known fire area at issue time (WUI-CAST's "not yet reported" rule).
3. **Validation.** Use spatial blocks within a fire (Roberts; Farajpoor's 0.17 AUC gap), and a held-out fire for any transfer claim. Zamanialaei's random split is the pattern to avoid.
4. **Baseline to beat.** A static pre-fire model (Farajpoor) reaches about 0.75 spatial AUC on Palisades. A dynamic model is only interesting if fire information available at the time adds skill over that baseline, at a stated lead time, on buildings not yet reached.
5. **No leakage from the future.** Exclude the final perimeter, post-fire imagery and dNBR, DINS construction fields, reconstructed intensity (ELMFIRE/HAMADA) and later neighbour outcomes. Use forecast weather, not observed weather, for the forecast window.
6. **Phase 3 imagery is not an in-fire observation.** The post images were captured on 2025-01-15/16 (Palisades) and 2025-01-10/14 (Eaton), days after most destruction on January 7–8. The Phase 3 classifier labels outcomes after the fact, so it cannot supply in-fire observations for these two fires.
