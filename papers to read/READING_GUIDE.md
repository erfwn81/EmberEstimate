# EmberEstimate: simple paper summaries

Prepared 29 November 2026. This guide covers all 16 readings in the research roadmap.
There are 15 verified local PDFs (144.2 MB total). Paper 14 has an online link
and summary, but its PDF download was blocked by the source sites.

**Reading on GitHub:** use each entry's Original source link for the articles. Source-paper
PDFs are local reading copies; Open local PDF links work only in the local project folder.
The [combined PDF study guide](../output/pdf/EmberEstimate_Five_Paper_Study_Guide.pdf) is
included in the repository.

Each entry explains the idea, its relevance to EmberEstimate, what to focus on, and a
limitation to keep in mind. These are brief orientation notes, not reproductions or
independent validations of the papers. For downloaded papers, titles, abstracts and
relevant methods/figures were inspected; not every page of every paper was read.

**Current shortlist:** read **05 → 04 → 03** closely and use **02 and 07** for selected
sections. See [the focused five-paper guide](<Focus - 5 papers/README.md>) for the selection
rationale and comparison of all 15 downloaded readings. The remaining papers are references
for later, with their detailed notes retained below.

Keep three questions separate: pre-fire susceptibility, forecasts made during the incident,
and assessment after the fire. Our proposed core is the second. Read each paper asking:
**What is predicted, what information was available at that time, and how was it tested?**

<a id="paper-01"></a>

## 01 - Preventing disaster: Home ignitability in the wildland-urban interface

**Cohen (2000)** | Before / physical foundations

[Open local PDF](01_Cohen_2000_Home_Ignitability.pdf) | [Original source](https://research.fs.usda.gov/treesearch/4688)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** published article.

**Simple summary:** A home can survive a nearby wildfire depending on how easily the building and its immediate surroundings ignite. The paper uses physical reasoning, experiments and fire observations to explain why large flames nearby do not alone determine the outcome.

**How it relates to EmberEstimate:** Use this to choose meaningful susceptibility features: what the house is made of, nearby combustible material, and ways heat or embers can reach it.

**Focus while reading:**

- Follow the structure-survival process in Figure 1 and the heat-versus-distance reasoning in Figure 2.
- Separate exposure to fire from the ability of a particular home to ignite.
- List which useful characteristics our imagery can measure and which require another source.

**Keep in mind:** It provides a physical foundation, not a trained model or a universal safe-distance rule.

<a id="paper-02"></a>

## 02 - Modeling Neighborhoods as Fuel for Wildfire: A Review

**Young et al. (2025)** | Before / connection to spread models

[Open local PDF](02_Young_2025_Neighborhoods_as_Fuel.pdf) | [Original source](https://doi.org/10.1007/s10694-025-01773-3)

**Reading priority:** Supporting paper - selected sections only. **Version:** published review.

**Simple summary:** This review compares features associated with home loss, home-vulnerability assessments and models that simulate fire moving through neighborhoods. It finds that these approaches do not consistently represent the same building characteristics, and that important data remain difficult to measure at scale.

**How it relates to EmberEstimate:** Use it to organize EmberEstimate around house susceptibility, neighborhood fuels and changing fire exposure. It is also a useful source of references for narrowing the research contribution.

**Focus while reading:**

- Study Section 3 and its comparisons of measured features, vulnerability indices and model inputs.
- Read Section 4 on data sources: which attributes can be collected before a fire for an entire community?
- Write down three useful features that our current project lacks.

**Keep in mind:** A feature correlated with loss in one study may behave differently at another scale or in another fire.

<a id="paper-03"></a>

## 03 - WUI-CAST: Real-Time Forecast Updating for Partially Observed Wildland-Urban Interface Fires

**Wang, Wang and Zhou (2026)** | During / closest forecasting work

[Open local PDF](03_Wang_2026_WUI_CAST.pdf) | [Original source](https://arxiv.org/abs/2610.24553)

**Reading priority:** Core paper - read closely. **Version:** arXiv preprint v1.

**Simple summary:** WUI-CAST represents buildings in changing fire states and updates their probabilities as sparse reports arrive. A retrospective Camp Fire demonstration compares forecasts with and without these updates. Its affected-building probability includes ignition and burning states, so it is different from a probability of eventual destruction.

**How it relates to EmberEstimate:** This is a direct reference for an EmberEstimate system that updates building risk during an incident. Compare its prediction target and information timing with ours before designing a new model.

**Focus while reading:**

- Read Sections 2.2 and 3.5: building states, observation assumptions and evaluation design.
- In Section 4.2/Table 4, distinguish future reports scored before assimilation from cumulative reports already used by the model.
- Read Section 5.3 on reporting delays, missing reports and simplified building characteristics; these motivate candidate experiments.

**Keep in mind:** A single-event preprint proof of concept and two short forecast windows do not establish performance on new fires. A newly received report can describe an earlier ignition. Full text is now downloaded; the earlier roadmap had checked only its abstract.

<a id="paper-04"></a>

## 04 - Fire risk to structures in California’s Wildland-Urban Interface

**Zamanialaei et al. (2025)** | Before / exposure and vulnerability

[Open local PDF](04_Zamanialaei_2025_California_Structure_Risk.pdf) | [Original source](https://doi.org/10.1038/s41467-025-63386-2)

**Reading priority:** Core paper - read closely. **Version:** published article.

**Simple summary:** The authors combine structure characteristics, spacing and reconstructed fire exposure across five California fires to model structure survival. The study illustrates why building vulnerability and the intensity of flame or ember exposure should be considered together.

**How it relates to EmberEstimate:** Use its feature organization and public analysis code as references for a tabular baseline. Then test whether genuinely time-available dynamic information improves that baseline.

**Focus while reading:**

- Identify the target label and the role of each of the five fires in training and evaluation.
- Separate building characteristics from flame/ember exposure variables.
- For every input, ask whether it existed before forecast issuance or was reconstructed after the event.

**Keep in mind:** Combining several fires is not the same as withholding an entire fire for testing. Feature explanations are not proof of a causal protective effect.

<a id="paper-05"></a>

## 05 - Explainable GeoAI for urban wildfire structure loss: vegetation and built environment in the 2025 Palisades Fire

**Farajpoor and Narimani (2026)** | Before / practical Palisades baseline

[Open local PDF](05_Farajpoor_2026_Palisades_GeoAI.pdf) | [Original source](https://doi.org/10.3389/frsus.2026.1975724)

**Reading priority:** Core paper - read closely. **Version:** published article; arXiv fallback explicitly identified if used.

**Simple summary:** This Palisades study uses pre-fire environmental and built-environment features with logistic regression and XGBoost. Its comparison of random and spatial validation is especially useful: reported XGBoost ROC-AUC drops from about 0.92 to 0.75 when using spatial blocks.

**How it relates to EmberEstimate:** It offers a concrete starting point for reproducing a static building-loss model before adding incident observations and weather forecasts. Public code and a separate data archive are linked in the article.

**Focus while reading:**

- Find the residential population, destruction label and feature definitions.
- Compare random versus spatial validation and the calibration of the two model families.
- Check feature dates and the exact article, code and dataset versions used.

**Keep in mind:** This is static, single-event analysis. If we tune on Palisades, it becomes development data and cannot also be an untouched final test.

<a id="paper-06"></a>

## 06 - A Case Study of the Camp Fire - Fire Progression Timeline

**Maranghides et al. (2021)** | During / historical timing evidence

[Open local PDF](06_Maranghides_2021_Camp_Fire_Timeline.pdf) | [Original source](https://doi.org/10.6028/NIST.TN.2135)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** NIST Technical Note 2135.

**Simple summary:** NIST reconstructs the Camp Fire's progression using interviews, imagery and other incident evidence. The report shows how spotting and multiple advancing fire pathways affected communities, and explains uncertainty in the underlying observations.

**How it relates to EmberEstimate:** Use it to assess whether EmberEstimate can support time-dependent verification. Final damage labels alone cannot tell us whether a house ignited during a particular forecast window.

**Focus while reading:**

- Start with the Executive Summary rather than reading all 421 PDF pages in order.
- Read Section 7, especially 7.5.5 on spatiotemporal uncertainties; then inspect Section 9 timelines and maps.
- For a few buildings or locations, record what time is established, how uncertain it is, and when that evidence became available.

**Keep in mind:** A timeline reconstructed after the fire is not automatically a stream of observations available to a live forecasting system.

<a id="paper-07"></a>

## 07 - Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure

**Roberts et al. (2017)** | All stages / trustworthy evaluation

[Open local PDF](07_Roberts_2017_Spatial_Temporal_Validation.pdf) | [Original source](https://doi.org/10.1111/ecog.02881)

**Reading priority:** Supporting paper - selected sections only. **Version:** author-hosted full text.

**Simple summary:** Ordinary random train/test splits can give misleading error estimates when observations share space, time or a group. The paper explains how validation should match the setting in which a model will later be used.

**How it relates to EmberEstimate:** Nearby houses, overlapping image crops and repeated forecasts are related. EmberEstimate needs event and spatial separation that match its claim about predicting for a new fire or area.

**Focus while reading:**

- Read Table 1 on matching evaluation to the modeling objective.
- Study Figure 2 and the discussion of block design and size.
- Sketch our split: keep all snapshots of one house together, account for shared imagery, and withhold whole fires for an unseen-fire claim.

**Keep in mind:** A spatial grid does not automatically guarantee independence. Within-fire validation and transfer to a new fire answer different questions.

<a id="paper-08"></a>

## 08 - Factors Associated with Structure Loss in the 2013-2018 California Wildfires

**Syphard and Keeley (2019)** | Before / house characteristics and inspection bias

[Open local PDF](08_Syphard_Keeley_2019_Structure_Loss_Factors.pdf) | [Original source](https://doi.org/10.3390/fire2030049)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** published article.

**Simple summary:** This study examines California inspection records to compare survived and destroyed structures and their recorded characteristics. Features related to ember entry, such as eaves and vents, help explain why the condition of a building matters alongside its surroundings.

**How it relates to EmberEstimate:** Use it to build a defensible feature wishlist and to understand limitations of inspection-based labels. It can also help explain what overhead imagery cannot observe reliably.

**Focus while reading:**

- Read the dataset description and how original damage categories become survived/destroyed labels.
- Inspect the comparisons of building characteristics, defensible space and defensive actions.
- Read the limitations: which structures were inspected and which fields were missing?

**Keep in mind:** Observed firefighting actions and post-fire records can be confounded with exposure and outcome. Do not interpret these associations as guaranteed effects of an intervention.

<a id="paper-09"></a>

## 09 - Housing Arrangement and Location Determine the Likelihood of Housing Loss Due to Wildfire

**Syphard et al. (2012)** | Before / neighborhood and location features

[Open local PDF](09_Syphard_2012_Housing_Arrangement.pdf) | [Original source](https://doi.org/10.1371/journal.pone.0033954)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** published article.

**Simple summary:** The paper studies how the arrangement and location of housing relate to wildfire loss in two southern California regions. It considers housing patterns together with landscape and environmental conditions, showing why a house should not be modeled in isolation.

**How it relates to EmberEstimate:** It motivates neighborhood features such as spacing, density, development edges and surrounding vegetation in a static EmberEstimate baseline.

**Focus while reading:**

- Start with Table 1 to see how candidate predictors are defined.
- Study Figure 2 and the modeled relationships rather than assuming that more density always means more or less risk.
- Compare the two regions and consider whether the same relationships should transfer to Eaton or Palisades.

**Keep in mind:** This is not an incident-time forecast. Associations learned in one region or development pattern need independent testing elsewhere.

<a id="paper-10"></a>

## 10 - FARSITE: Fire Area Simulator-model development and evaluation

**Finney (1998)** | During / spread-model foundations

[Open local PDF](10_Finney_1998_2004_FARSITE.pdf) | [Original source](https://doi.org/10.2737/RMRS-RP-4)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** USDA research paper, revised 2004.

**Simple summary:** FARSITE simulates fire growth using fuels, terrain and weather, with representations of processes such as surface spread, crown fire and spotting. The report explains the model's components, assumptions and behavior in test conditions.

**How it relates to EmberEstimate:** Potential outputs can describe exposure around houses. EmberEstimate would still need a separately evaluated link from that exposure to building destruction.

**Focus while reading:**

- Identify the required fuel, terrain and weather inputs.
- Read how spread and spotting are represented and where assumptions enter.
- Read the Discussion and Conclusions, then list which useful exposure outputs could be obtained without rebuilding the simulator.

**Keep in mind:** The downloaded report is the 2004 revision of the 1998 publication. Simulated burned area is not the same outcome as an individual home being destroyed.

<a id="paper-11"></a>

## 11 - Coupled atmosphere-wildland fire modeling with WRF 3.3 and SFIRE 2011

**Mandel, Beezley and Kochanski (2011)** | During / coupled atmosphere and fire

[Open local PDF](11_Mandel_2011_WRF_SFIRE.pdf) | [Original source](https://doi.org/10.5194/gmd-4-591-2011)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** published article.

**Simple summary:** WRF-SFIRE couples a weather model and a fire-spread model: wind influences the fire, while heat and moisture released by the fire influence the atmosphere. The paper describes the physical representation, numerical approach and implementation.

**How it relates to EmberEstimate:** It explains why an eventual physics-informed EmberEstimate model might use evolving wind and exposure fields. It is background for a later integration, not a prerequisite for the first tabular baseline.

**Focus while reading:**

- Trace the information exchanged between the atmosphere and fire components.
- Separate the resolution and variables of the weather grid from those of the fire grid.
- Identify what the model outputs and what extra assumptions would be needed to estimate house loss.

**Keep in mind:** This is a historical model description, not current installation guidance. It does not establish a complete model of ember entry or structure-to-structure ignition.

<a id="paper-12"></a>

## 12 - Fire-EnSF: Wildfire Spread Data Assimilation using Ensemble Score Filter

**Shi, Wang and Liu (2025)** | During / updating spread forecasts

[Open local PDF](12_Shi_2025_Fire_EnSF_Preprint.pdf) | [Original source](https://arxiv.org/abs/2510.15954)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** arXiv preprint v1; journal version has a different title.

**Simple summary:** Fire-EnSF combines FARSITE predictions with fire-boundary observations using an ensemble filtering method. The aim is to correct evolving perimeter forecasts as observations arrive, rather than let an initial simulation run without correction.

**How it relates to EmberEstimate:** Its update cycle is relevant to maintaining a current exposure estimate for houses. A separate building-loss component would still be necessary.

**Focus while reading:**

- Draw the predict-observe-update loop before working through the filtering equations.
- Check what observations, weather and landscape layers each case study uses and when they would have been available.
- Inspect the domain defined around the final perimeter centroid; replace retrospective choices for a strict forecast replay.

**Keep in mind:** This folder contains the 2025 arXiv v1 preprint. A later journal version has a different title; results and details should not be mixed without checking versions.

<a id="paper-13"></a>

## 13 - xBD: A Dataset for Assessing Building Damage from Satellite Imagery

**Gupta et al. (2019)** | After / imagery dataset and labels

[Open local PDF](13_Gupta_2019_xBD_Dataset.pdf) | [Original source](https://arxiv.org/abs/1911.09296)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** arXiv preprint v1, 21 November 2019.

**Simple summary:** xBD provides paired disaster imagery, building polygons and a four-level damage scale across multiple disaster types. The paper describes collection, annotation, alignment issues, class imbalance and baseline damage-classification models.

**How it relates to EmberEstimate:** It is useful for the existing EmberEstimate imagery-assessment work and for understanding label and registration problems. It does not provide everything needed for forecasting houses during a wildfire.

**Focus while reading:**

- Read Section 4 and the Joint Damage Scale; compare its categories with DINS rather than assuming they match.
- Read Section 5.3 on alignment, missing polygons and resolution differences.
- Inspect Sections 6.1 and 7.4 on splits and metrics; a challenge split is not automatically an event-held-out split.

**Keep in mind:** Downloading this paper does not download the dataset or grant new dataset rights. Post-fire imagery of a target house cannot inform an earlier prediction of that house.

<a id="paper-14"></a>

## 14 - DamageMap: A post-wildfire damaged buildings classifier

**Galanis et al. (2021)** | After / observed damage classification

**PDF not downloaded** | [Original source](https://doi.org/10.1016/j.ijdrr.2021.102540)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** author-uploaded journal pre-proof if ResearchGate is used; inspect front matter.

**Simple summary:** DamageMap classifies a building as damaged or undamaged from post-fire imagery, separating the classification task from locating the building. It is intended to speed assessment after a wildfire rather than forecast which house will burn next.

**How it relates to EmberEstimate:** It is a useful comparison for EmberEstimate's post-fire image classifier. It also clarifies which part of the existing project can support the new forecasting objective without being the forecast model itself.

**Focus while reading:**

- Follow how building locations are obtained and how post-fire crops become classifier inputs.
- Check the damaged/undamaged definition and which wildfire events are used for development versus independent testing.
- Look for errors caused by image resolution, appearance changes or a different fire.

**Keep in mind:** The publisher and public mirror download routes failed in this session. This note uses the authors' public abstract and methods description; it does not claim a downloaded or fully reviewed PDF.

Public reading routes: [author page](https://krishnakrao.github.io/publication/damagemap), [author-uploaded full-text page](https://www.researchgate.net/publication/354201178_DamageMap_A_post-wildfire_damaged_buildings_classifier), [UNDRR PreventionWeb mirror](https://www.preventionweb.net/publication/damagemap-post-wildfire-damaged-buildings-classifier).

<a id="paper-15"></a>

## 15 - On Calibration of Modern Neural Networks

**Guo et al. (2017)** | All stages / reliable probability estimates

[Open local PDF](15_Guo_2017_Probability_Calibration.pdf) | [Original source](https://proceedings.mlr.press/v70/guo17a.html)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** published conference paper.

**Simple summary:** A model can classify well while being too confident about its answers. This paper studies that gap and compares methods for adjusting neural-network confidence, including temperature scaling.

**How it relates to EmberEstimate:** If EmberEstimate reports a probability of destruction, that number should be checked against observed frequencies. Ranking houses well and reporting reliable risk percentages are separate goals.

**Focus while reading:**

- Understand the confidence histograms and reliability diagrams in Figure 1.
- Read the calibration-method comparison and temperature-scaling explanation.
- Plan separate data for fitting calibration and evaluating it, and examine results by fire rather than only pooled across all houses.

**Keep in mind:** Temperature scaling is not a universal fix, and calibration on familiar data does not guarantee calibrated probabilities for an unseen wildfire.

<a id="paper-16"></a>

## 16 - A review of machine learning applications in wildfire science and management

**Jain et al. (2020)** | Before, during and after / broad orientation

[Open local PDF](16_Jain_2020_Wildfire_Machine_Learning_Review.pdf) | [Original source](https://doi.org/10.1139/er-2020-0019)

**Reading priority:** Reference for later - outside the current shortlist. **Version:** author preprint v2, 19 August 2020, of the published review.

**Simple summary:** This review maps machine learning across wildfire detection, fuels, weather, occurrence, spread, effects and management. It discusses common methods and challenges involving data, interpretation and generalization.

**How it relates to EmberEstimate:** Use it to place EmberEstimate in the literature and search for relevant methods without confusing regional ignition occurrence, perimeter prediction and building destruction.

**Focus while reading:**

- Start with the six problem domains listed in the abstract.
- Read the sections on fire behavior prediction, fire effects, and generalization in the Discussion.
- Select a few directly relevant references; do not try to implement every model family described.

**Keep in mind:** The downloaded file is the 2020 author preprint v2, including a long reference list. It provides background and does not cover all developments through 2026.

## One small task after each paper

Write four sentences in your research notebook:

1. This paper predicts or measures ______.
2. Its inputs would / would not be available at our forecast time because ______.
3. One idea we could test in EmberEstimate is ______.
4. One limitation our evaluation must address is ______.

After the three core papers, bring a one-page proposal to Professor Homayoun: target,
available timing evidence, development/test fires, simplest baseline and intended contribution.
If ignition timing is unavailable, an eventual-destruction forecast is a more defensible
starting point than claiming ignition within the next few hours.
