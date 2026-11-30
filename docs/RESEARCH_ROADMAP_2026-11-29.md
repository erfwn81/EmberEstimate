# EmberEstimate: literature and research roadmap

Prepared 29 November 2026, America/Los_Angeles, following the discussion with Professor
Homayoun. This is a proposed research direction and reading guide, not an adopted experiment
protocol or evidence of a working forecasting model.

Reading-priority update: the [five-paper shortlist](<../papers to read/Focus - 5 papers/README.md>)
supersedes the broad reading order below. It recommends three core papers and two targeted
supporting readings, with a reasoned comparison of all 15 downloaded full texts.

## 1. Recommended research question

**During an ongoing wildfire, can information available at the time of a forecast improve
the ranking and probability estimates of eventual residential destruction, compared with
models using only pre-fire conditions? Does the improvement transfer to an unseen fire?**

Make forecasting during the fire the core study. Use pre-fire conditions to describe
susceptibility and post-fire inspections to verify outcomes. Treat these as connected stages
of one study rather than three independent prediction projects.

| Stage | Question | Potential inputs | Required outcome evidence |
| --- | --- | --- | --- |
| Before a fire | Which homes are more susceptible under specified fire-exposure conditions? | Building and neighborhood characteristics, vegetation, terrain, scenario weather | Historical inspected outcomes and a clearly defined exposure population |
| During a fire | Given what is known now, which homes face the greatest future destruction risk? | Pre-fire features plus current fire observations and weather forecasts already issued | Final outcomes; timing and current-state evidence if predicting within a specified horizon |
| After a fire | Which homes were damaged, and how severely? | Post-fire imagery, inspections, paired imagery where appropriate | Independently verified damage labels |

A model trained on inspected, exposed houses estimates a conditional outcome in that selected
population. It does not automatically estimate annual wildfire risk for every house in a city.

### Choose an outcome that the data can support

Start with **destroyed versus not destroyed**, retaining original inspection categories and
reporting their mapping. “Not destroyed” can include damaged houses; it does not mean
“unburned.” Unknown, inaccessible, missing and uninspected buildings are not negative labels.
Limit the initial population to residential houses, with accessories and other uses handled
separately.

At issue time, define which houses are eligible for a future-outcome forecast. Prefer houses
known to be unburned; identify unknown current states explicitly. Otherwise an apparent
forecast may simply identify a house that had already burned without being reported.

Final inspection labels alone cannot establish **ignition in the next three or six hours**.
That target additionally needs credible ignition-time intervals, a reliable current-state
definition, and treatment of observations that end before the forecast horizon. If these
are unavailable, retain the eventual-destruction target and state the limitation.

## 2. What already exists: an ordered reading list

Read items 1–8 first. Items 9–16 supply physical-model context, complementary methods and
evaluation guidance. Publication and preprint status are distinguished below. The research
questions attached to each item are recommendations for EmberEstimate, not claims made by
the authors.

### First pass: understand the task and the closest work

**1. Cohen (2000), “Preventing disaster: Home ignitability in the wildland-urban interface.”**
Journal of Forestry 98(3):15–21. [Official USFS record](https://research.fs.usda.gov/treesearch/4688).

Read for the physical basis of home ignition and the role of the home and its immediate
surroundings. This provides a way to question whether a feature measures susceptibility,
exposure, or merely location. It is foundational discussion, not a trained forecasting
algorithm. Ask: what relevant home characteristics can our actual sources measure reliably?

**2. Young et al. (2025), “Modeling Neighborhoods as Fuel for Wildfire: A Review.”**
Fire Technology 61:5049–5071.
[Published review](https://doi.org/10.1007/s10694-025-01773-3).

Read to understand how structures and neighborhoods enter wildfire models, including their
role as fuel. Use it to organize empirical vulnerability models and models of spread.
Ask: which mechanisms matter at building scale, and which are absent from our chosen
simulator or imagery features?

**3. Wang, Wang and Zhou (2026), “WUI-CAST: Real-Time Forecast Updating for Partially
Observed Wildland-Urban Interface Fires.”**
[arXiv preprint, submitted 17 October 2026](https://arxiv.org/abs/2610.24553).

This is especially close to the professor's objective: a dynamic Bayesian model combines
ember and structural propagation with updates from sparse reports. The abstract describes
a retrospective Camp Fire proof of concept using two 30-minute forecast windows. It is
prior work to compare against, not proof of general operational readiness. Ask: what does
the system know at each update, and how are unobserved building states handled?

Verification limit: the abstract and bibliographic record were checked; the approximately
20 MB full-text PDF exceeded the browsing tool's fetch limit. Full methods and code
availability still require checking before selecting it as an implemented baseline.

**4. Zamanialaei et al. (2025), “Fire risk to structures in California’s Wildland-Urban
Interface.”**
Nature Communications 16:8041.
[DOI](https://doi.org/10.1038/s41467-025-63386-2),
[accessible full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC12394485/).

The study combines structure characteristics, spacing and reconstructed exposure across
Tubbs, Thomas, Camp, Kincade and Glass. It is useful for distinguishing vulnerability from
exposure and designing tabular baselines. Pooled multi-fire data with random splits do not
establish generalization to an entirely withheld fire. Audit whether each inspection
attribute or reconstructed exposure would exist at a forecast's issue time.

Authors' resources:
[code](https://github.com/berkeley-firelab/DINS_data_analysis) and
[data archive DOI](https://doi.org/10.5281/zenodo.15776778).

**5. Farajpoor and Narimani (2026), “Explainable GeoAI for urban wildfire structure loss:
vegetation and built environment in the 2025 Palisades Fire.”**
Frontiers in Sustainability 7:1975724, published 7 October 2026.
[Published article](https://doi.org/10.3389/frsus.2026.1975724).

A practical static baseline: 9,883 inspected residential structures, pre-fire environmental
and built-environment features, logistic regression and XGBoost. XGBoost ROC-AUC falls from
about 0.92 with random splits to 0.75 with spatial blocks. This is a single-event
susceptibility study, not an active-fire forecast. Ask whether dynamic features add value
under stronger event-held-out evaluation. Repository and archive titles/estimates differ
between versions: pin the article, data version and code revision together.

**6. Maranghides et al. (2021), “A Case Study of the Camp Fire – Fire Progression Timeline.”**
NIST Technical Note 2135.
[Official report](https://www.nist.gov/publications/case-study-camp-fire-fire-progression-timeline),
[DOI](https://doi.org/10.6028/NIST.TN.2135).

This reconstructs the first 24 hours using more than 2,200 observations. Read it to assess
whether a historical event can support time-dependent verification. Retrospectively
assembled evidence is not automatically information responders had in real time. Do not
assume an exact ignition timestamp exists for every building. Record timing uncertainty,
geographic coverage and any restrictions on underlying observations.

**7. Roberts et al. (2017), “Cross-validation strategies for data with temporal, spatial,
hierarchical, or phylogenetic structure.”**
Ecography 40:913–929.
[DOI](https://doi.org/10.1111/ecog.02881),
[author-hosted paper](https://www.biom.uni-freiburg.de/mitarbeiter/dormann/roberts-et-al-2017-ecography.pdf/at_download/file).

Read before choosing train/test splits. Neighboring houses, overlapping imagery and repeated
forecasts share information. Design splits around the intended generalization claim.
Spatial blocking alone is not a guarantee of independence or transfer to another incident.
Ask: can any house, shared imagery, neighborhood group or fire leak across our split?

**8. Syphard and Keeley (2019), “Factors Associated with Structure Loss in the 2013–2018
California Wildfires.”**
Fire 2(3):49. [Published article](https://doi.org/10.3390/fire2030049).

Useful for hardening, defensible-space variables and the limitations of inspection data.
Destroyed houses were preferentially represented, and recorded defensive actions can be
confounded with exposure and outcomes. Its binary category mapping is study-specific;
do not silently reuse it. Ask which variables were known before the outcome and whether
the inspected sample represents the population we intend to score.

### Second pass: methods and complementary tasks

**9. Syphard et al. (2012), “Housing Arrangement and Location Determine the Likelihood of
Housing Loss Due to Wildfire.”**
PLOS ONE 7(3):e33954.
[Published article](https://doi.org/10.1371/journal.pone.0033954).

Read for building arrangement, location and environmental context as susceptibility
predictors. It motivates neighborhood features beyond individual roof appearance.
These are static associations, not evidence of a model forecasting during an incident.
Ask how density, spacing and vegetation interact with the exposure population.

**10. Finney (1998; revised 2004), “FARSITE: Fire Area Simulator—model development and
evaluation.”**
USDA Research Paper RMRS-RP-4.
[Official record](https://research.fs.usda.gov/treesearch/4617),
[DOI](https://doi.org/10.2737/RMRS-RP-4).

A foundation for understanding fire-growth simulation driven by fuels, weather and terrain.
Use simulated spread or arrival estimates as possible exposure features. A fire-growth
simulator does not by itself output a validated probability that an individual house will
be destroyed. Ask what uncertainty and structural ignition pathways remain outside it.

**11. Mandel, Beezley and Kochanski (2011), “Coupled atmosphere-wildland fire modeling
with WRF 3.3 and SFIRE 2011.”**
Geoscientific Model Development 4:591–610.
[Published article](https://doi.org/10.5194/gmd-4-591-2011).

Read if atmosphere–fire coupling is part of the eventual contribution. It explains why
wind, fire and heat can interact. This does not establish a ready building-destruction
model or coverage of all ember/structure-spread mechanisms. First establish a valid
building-level experiment; use existing validated exposure outputs before undertaking
a major simulator integration.

**12. Shi, Wang and Liu (2025 preprint), “Fire-EnSF: Wildfire Spread Data Assimilation
using Ensemble Score Filter.”**
[Original preprint](https://arxiv.org/abs/2510.15954),
[readable methods](https://arxiv.org/html/2510.15954v1).
A later journal version has the title “Fire-EnSF: Data Assimilation for Wildfire Spread
Models Using Ensemble Score Filter” ([journal DOI](https://doi.org/10.1029/2025JH001173));
the original preprint version is the methods source used here.

Useful for updating FARSITE perimeter forecasts with observations; the target is spread,
not house destruction. The preprint defines its simulation domain using the final
reported perimeter centroid. For our strict historical forecast replay, choose the domain
using only information available at issue time. This is a reproducibility question to
address, not a reason to disregard the method.

**13. Gupta et al. (2019), “xBD: A Dataset for Assessing Building Damage from Satellite
Imagery.”**
[Dataset paper](https://arxiv.org/abs/1911.09296).

Useful for post-disaster paired imagery and damage-assessment development. Its categories
and annotation process differ from DINS. It does not alone provide the fire trajectories,
release timestamps and building ignition times required for active-fire forecasting.
Access and intended-use terms must be checked separately. It is a supporting source,
not the first dependency for the proposed forecasting study.

**14. Galanis et al. (2021), “DamageMap: A post-wildfire damaged buildings classifier.”**
International Journal of Disaster Risk Reduction 65:102540.
[Published article](https://doi.org/10.1016/j.ijdrr.2021.102540),
[authors' code](https://github.com/MariosGalanis/DamageMap).

Relevant to the project's existing post-fire image-classification branch. It classifies
damage from imagery after a fire, a different information setting from predicting future
loss. Consider it for retrospective assessment or verification assistance. Post-fire
images of a target house cannot become inputs to an earlier forecast of that house.

**15. Guo et al. (2017), “On Calibration of Modern Neural Networks.”**
ICML, PMLR 70:1321–1330.
[Paper and proceedings record](https://proceedings.mlr.press/v70/guo17a.html).

Read to distinguish a useful ranking from reliable probabilities. A score of 0.8 should
have an interpretable relationship to observed frequency. Fit any calibration transform
using development data, then evaluate it on held-out data. This paper is general methods
background; it does not establish calibration under wildfire domain shift.

**16. Jain et al. (2020), “A review of machine learning applications in wildfire science
and management.”**
Environmental Reviews 28:478–505.
[Journal DOI](https://doi.org/10.1139/er-2020-0019),
[author preprint](https://arxiv.org/abs/2003.00646).

Use for broad orientation and terminology. Separate ignition occurrence, landscape fire
spread, impacts and management: good performance on one target does not establish
building-level loss forecasting. Follow the review's relevant references rather than
treating every wildfire machine-learning paper as a direct competitor.

## 3. Existing resources to build on

| Resource | Practical use | Verified access and remaining checks |
| --- | --- | --- |
| [Palisades GeoAI repository](https://github.com/MohammadrezaNarimaniUCDavis/Palisades_Urban_Wildfire_GeoAI) | Most convenient starting point for a static tabular reproduction | Public code with MIT license; pipeline and analysis-ready materials described. Input data retain their own terms. Pin a commit and inspect provenance before reuse. |
| [Palisades Zenodo v1.0.0](https://zenodo.org/records/22061862) | Feature tables, spatial boundary, diagnostics and underlying raster package | Record lists derived data 66.8 MB and raw rasters 298.4 MB; CC BY 4.0 is posted with original-source license qualifications. No archive downloaded in this review. |
| [Berkeley DINS analysis](https://github.com/berkeley-firelab/DINS_data_analysis) | Multi-fire methods, feature organization, model and explanation code | Public notebooks/scripts checked. A permissive license was not established from the inspected landing page/README. The linked Zenodo archive could not be inspected through the browser; resolve before copying or distributing materials. |
| [Fire-EnSF repository](https://github.com/Song-Platelet/Fire-EnSF) | Optional observation-update/spread-model prototype | MIT code license displayed; integrates a compiled FARSITE executable. README notes environment and LANDFIRE access issues. Availability does not establish successful reproduction on this machine or rights to every dependency/input. |
| [DamageMap repository](https://github.com/MariosGalanis/DamageMap) | Supporting post-fire image-classification reference | Public code checked; a license file is listed, but its contents were not verified in this review. Inspect code, weights and image terms separately. |

**Choose the development/test role of Palisades before opening new experiments.** If we
reproduce, tune or select features on the published Palisades feature table, Palisades
becomes development/replication data. It cannot also be described as an untouched final
test fire. If Eaton and Palisades must both remain final evaluation events, develop on
external historical fires and use the Palisades code only as a methods reference.

The newly found tabular data are a different route from the current image-pair pilot.
They need their own label, geometry, timing, provenance and intended-use review. They do
not automatically clear existing rights questions or convert the pilot into training data.
Code licenses and archive licenses do not erase source-specific restrictions.

## 4. Data required for a defensible forecast replay

For each candidate input, record **what it represents, when it was measured, when it was
released or received, and whether the research system could have obtained it by the issue
time**. A historical replay, or hindcast, should reproduce that information constraint.

| Information | Candidate source | Main audit question |
| --- | --- | --- |
| House locations and pre-fire characteristics | Existing footprint sources; dated imagery and documented attributes | Was this version available before the fire? Is each point linked to the correct residential building? Do not assume roof/vent properties can be read reliably from ordinary RGB imagery. |
| Vegetation and fuels | Pre-fire Sentinel/Landsat products; [LANDFIRE](https://www.landfire.gov/data) | Check observation period and actual release date. LANDFIRE's site lists LF2025 full-CONUS release on 27 October 2026: a product's name year is not its availability date. |
| Terrain | [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) | Check coverage, resolution, vertical conventions and version. |
| Incident location and fire progression | [NIFC catalog](https://data-nifc.opendata.arcgis.com/), incident archives, qualified observations | Is a polygon a contemporaneous observation or the final perimeter? Historical progression coverage and publication timestamps remain to be established event by event. |
| Satellite fire observations | [NASA VIIRS 375 m near-real-time product documentation](https://modaps.modaps.eosdis.nasa.gov/services/about/products/viirs-land-c2-nrt/vj214imgtdl_nrt.html) | Coarse detections are fire context, not building ignition labels. Check product-specific latency, cloud/smoke limitations and missing observations; no detection does not prove a house is safe. |
| Weather forecasts | [NOAA HRRR](https://rapidrefresh.noaa.gov/hrrr/) and its linked archives | Use archived forecast cycles actually issued before the prediction, recording lead and valid times. Its approximately 3 km grid does not measure wind at an individual roof. Future observed weather is not an issued forecast. |
| Final damage outcomes | Existing CAL FIRE/LA County inspection records and source documentation | Check damage category, residential type, inspection selection, duplicates, spatial association and unknown outcomes. An inspection date is not an ignition time. |
| Time-dependent outcome evidence | [NIST Camp Fire investigation](https://www.nist.gov/programs-projects/wildland-urban-interface-wui-fire-data-collection-parcel-vulnerabilities/nist/fire) and incident-specific records | Does evidence establish an ignition interval and state at forecast issuance? When did the information become available? |
| Post-fire verification imagery | Existing NOAA/Maxar and other approved sources | Use to assess later outcomes. Only information already available at issuance may inform a future forecast; retain source-specific terms. |

Use small event-specific subsets. This review downloaded no new imagery/data archives,
installed no packages and executed none of the external research code.

### Minimal table for a historical forecast experiment

One row should represent a **building at one forecast issue time**, with:

- Internal building identifier, event, residential type and preassigned split.
- Issue time, current-state evidence and its receipt time; explicit unknown-state flag.
- Static features and source/version dates.
- Dynamic fire observations and their observation/receipt times.
- Weather forecast issue time, valid time and lead; dynamic exposure features.
- Final destruction label, source, association confidence and uncertainty.
- Ignition interval only if supported; missingness and label-coverage flags.
- A provenance record and intended-use status for every source.

Define the study region using knowledge available at the issue time. A final perimeter,
later-observed burning neighbors, future measured weather, post-fire target imagery or
postdated fuel/building layers must not silently enter the forecast. Simulation outputs
are uncertain predictors, not ground truth.

## 5. Model and evaluation design

Start with interpretable tabular models. Deep image encoders, graph models or Bayesian
updates become justified when there is a sound dataset and a specific hypothesis they test.

Compare on the **same eligible houses, issue times and outcomes**:

1. A training-population prevalence baseline.
2. A simple current-fire distance and wind baseline.
3. Static building/neighborhood/environmental features with logistic regression and XGBoost.
4. The same models plus time-available fire observations and issued weather forecasts.
5. Optional simulated exposure, followed by sparse-observation updates if feasible.

These comparisons test whether each additional source helps. Do not credit a complex
model for differences caused by easier houses, later information or a different sample.
Fit preprocessing, feature selection, imputation, tuning and calibration on development
data only. Audit whether inspection-record features genuinely existed before the outcome.

Keep every forecast snapshot of a house within its assigned split. Group overlapping
image crops and dependent neighborhoods appropriately. For an unseen-fire claim, reserve
entire fires; spatial validation within one fire answers a different question. Choose
separation distances based on feature footprints and dependence rather than assuming a
grid cell size guarantees independence. Preserve an untouched final test after selecting
methods and thresholds.

Report:

- Positive/negative/unknown counts and label coverage by fire and issue time.
- Precision–recall AUC and precision/recall at fixed ranking budgets, such as the highest
  10% of eligible houses. State the budget and denominator.
- False alarms and missed destroyed houses; ROC-AUC as a secondary ranking measure.
- Brier score and reliability plots for probabilities. A high ranking score is not evidence
  of calibrated risk.
- Results by held-out fire, issue time and available lead time. Only report lead-time
  accuracy if timing truth supports it.
- Sensitivity to delayed or missing observations, uncertain associations and unavailable
  features. An uncertain or missing estimate should remain visible.
- Complete update time, including data retrieval/preprocessing and simulation, rather
  than only neural-network inference time.

Repeated forecasts for one building are not independent observations. Use uncertainty
analysis that respects event/building dependence; with few fires, say clearly that
cross-event uncertainty is poorly estimated. Do not turn SHAP explanations or retrospective
feature associations into causal claims about how many houses an intervention would save.

## 6. A plausible contribution to discuss with Professor Homayoun

“Predicting which houses burn with AI” is already an active area. Neither adding XGBoost
nor combining a simulator with machine learning is sufficient by itself to establish
novelty. WUI-CAST is particularly relevant prior art to read closely.

A more specific candidate contribution is an **auditable comparison of building-level
destruction forecasts across unseen fires, under realistic information delays and missing
observations**. Test whether dynamic exposure improves both ranking and calibration over
static susceptibility models. Potential extensions include:

- Measuring how forecast skill changes when observations arrive late or cover few houses.
- Testing transfer between incidents with different weather, fuels and building patterns.
- Representing uncertain building states and declining to issue precise probabilities
  when inputs are inadequate.
- Measuring whether simulation features add enough skill to justify their update cost.

These are hypotheses to investigate, not verified literature gaps. A focused methods
review and advisor agreement should precede a novelty claim.

## 7. An eight-week initial research cycle

This is a staged plan with data gates, not a promise of a completed validated system in
eight weeks. If data or rights are unavailable, the corresponding deliverable is a
documented feasibility result and revised scope.

| Week | Work | Concrete deliverable / decision |
| --- | --- | --- |
| 1 | Read Cohen, Young and WUI-CAST; define the population, prediction issue time and outcome | One-page research question distinguishing eventual destruction from timed ignition |
| 2 | Inspect Palisades/Berkeley resources and candidate incident timelines; audit intended use and versions | Data feasibility matrix; fixed development/test fire roles before experiments |
| 3 | Construct a small historical replay for one development event at two or three issue times | Provenance-backed table; decision on whether timed ignition or only eventual destruction is supportable |
| 4 | Implement prevalence, distance/wind and static logistic/XGBoost baselines | Reproducible development results with dependence-aware splits and counts |
| 5 | Add time-available observations and issued weather; optionally validated precomputed simulation exposure | Matched comparison isolating the value of dynamic information |
| 6 | Replay successive issue times and stress-test delays/missing observations | Forecast trajectories and sensitivity report, with explicit unknown states |
| 7 | Evaluate frozen choices on held-out fires; assess calibration, errors and full update cost | Event-specific result tables and an honest generalization assessment |
| 8 | Write methods, limitations and findings; build a clearly retrospective map demonstration | Research note and advisor review; next experiment defined from actual evidence |

Amend/preregister the new protocol **before** real-data experiments. Do not silently reuse
the current post-fire classifier protocol for a different forecasting target. An external
replication can establish reproducibility, but it does not by itself establish a novel
research contribution.

## 8. What this means for the existing repository

Reuse the project's provenance, association/QC tooling, source inventory, evaluation
infrastructure and clearly labeled demonstration interface where appropriate. Reposition
the paired pre/post-fire damage classifier as a supporting assessment component. A future
risk model needs a separate input path that excludes post-outcome information.

The current frozen pilot contains 157 records, with 11 accepted examples, all destroyed
Eaton houses. Existing readiness documentation records zero real classifier-training-eligible
examples under its gates. These counts do not establish a balanced forecasting dataset.
The new tabular route can use task-appropriate quality checks; it still requires an
independent review and versioned dataset rather than inheriting eligibility automatically.

This literature work changes no labels, QC decisions, models, data rights or preregistered
splits. It does not modify the separate WRF-SFIRE project. The earlier no-push restriction
remains in force.

## 9. Decisions for the next advisor meeting

1. Is the primary outcome eventual destruction, any damage, or timed ignition? What timing
   evidence makes that choice feasible?
2. Is the study retrospective method development, or does it claim live forecasting?
3. Which fires are development data and which remain untouched evaluation events? Is
   Palisades a replication dataset or a final test, but not both?
4. Which sources are available with timestamps and permitted for the intended research?
5. Is the contribution dynamic information, transfer, uncertainty/latency robustness, or
   a new propagation model? Which baseline must it beat?

For each paper, maintain a short worksheet: task; input availability; population and label
definitions; dataset/code/version; split unit; metrics; strongest limitation; and one
experiment it motivates. This turns reading into an experiment design rather than a list
of disconnected summaries.

## 10. Review scope and verification limits

This is a targeted, source-linked literature survey as of 29 November 2026, not an exhaustive
systematic review. Sources are original papers, author repositories and official agency
documentation. Bibliographic records, abstracts and selected full-text methods were checked;
not every cited paper received a line-by-line methods review.

WUI-CAST full-text retrieval exceeded the browser limit. Direct Nature access required a
cookie flow; its PMC full text was used. The Berkeley Zenodo archive, some JavaScript-only
agency catalogs and the main NASA FIRMS page were not fully readable through this browser;
official product documentation and accessible primary records were used where possible.
The Fire-EnSF journal DOI was identified, but the accessible preprint supplied the inspected
methods. The DamageMap license contents remain unverified.

Repository visibility and posted licenses were inspected, but external code was not run
and datasets were not downloaded or independently validated. Numeric paper results describe
their own study designs and are not directly comparable benchmarks or EmberEstimate results.
