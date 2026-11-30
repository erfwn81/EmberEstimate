# EmberEstimate: read three papers, skim two

**Combined reading document:** [Open the 20-page PDF study guide](../../output/pdf/EmberEstimate_Five_Paper_Study_Guide.pdf).
It contains detailed summaries of all five selected papers, plain-language methods,
reported findings, limitations, examples and an EmberEstimate research plan.

Prepared 29 November 2026. This shortlist replaces the earlier broad reading order.
It is selected for **forecasting risk to individual houses during an active wildfire**.
The original collection remains available as a reference library.

**Read papers 1-3 closely, in the order below. Use papers 4-5 for selected sections.**
If you have time for only three, stop after WUI-CAST. Read the validation guidance before
designing experiments. The five PDFs in this folder are copies of already downloaded files;
their contents match the original collection.

## How I selected them

I compared all 15 downloaded readings using their task, inputs, relevant methods/results,
evaluation and practical role in EmberEstimate. I used the existing full texts and targeted
sections, not a line-by-line review of every page. The five selected publication records
were also checked against primary sources.

The deciding questions were:

1. Does it address individual buildings and the professor's active-fire objective?
2. Does it supply a useful starting model, feature framework or evaluation method?
3. What evidence supports its claims, and what remains untested?
4. Does it add something the other selected papers do not already provide?
5. How much reading is necessary to make progress now?

Citation count was not used as a ranking. It would mix broad, older methods papers with
very recent, directly relevant work. These are priorities for this project stage, not a
ranking of the overall scientific quality of the authors or journals.

| Read order | Original paper number | Selection | Use in EmberEstimate |
| --- | --- | --- | --- |
| 1 | 05 | Palisades GeoAI - core | Build and understand a static starting model |
| 2 | 04 | California structure risk - core | Choose building and exposure features |
| 3 | 03 | WUI-CAST - core | Understand incident-time forecast updates |
| 4 | 02 | Neighborhoods review - selected sections | Check physical meaning and feature availability |
| 5 | 07 | Validation guide - selected sections | Design a credible test on unseen fires |

The combined PDF study guide is included in the repository. On GitHub, use the source
links below for the original articles. Their five local PDF copies remain excluded from Git.

## 1. Palisades GeoAI: the most practical starting point

**Farajpoor and Narimani (2026), Explainable GeoAI for urban wildfire structure loss:
vegetation and built environment in the 2025 Palisades Fire.** Published research article.

[Local PDF](1_Palisades_GeoAI.pdf) | [Published source](https://doi.org/10.3389/frsus.2026.1975724)

**Simple summary:** The study links inspected Palisades residential structures to pre-fire
environmental and built-environment features. It compares logistic regression and XGBoost
and finds substantially weaker performance with spatially separated validation than with
random splits.

**Why I selected it:** It closely matches our study area and supplies a concrete static
baseline with linked public code/data. My recommendation is to understand this pipeline
before adding incident-time information.

**Focus on:**

- Which houses and damage categories define the outcome?
- Which pre-fire variables enter the model, and at what neighborhood scale?
- How do spatial validation and probability calibration change the interpretation?

**Produce after reading:** A sketch of a static baseline: population, outcome, feature
table, model and validation split. Do not treat the published scores as our results.

**Limit:** This is a single-event retrospective study, not active-fire forecasting.
If we develop on Palisades, it cannot also be an untouched final test.

## 2. California structure risk: the empirical foundation

**Zamanialaei et al. (2025), Fire risk to structures in California's Wildland-Urban
Interface.** Published in Nature Communications.

[Local PDF](2_California_Structure_Risk.pdf) | [Published source](https://doi.org/10.1038/s41467-025-63386-2)

**Simple summary:** This study combines structure characteristics, spacing and reconstructed
exposure across five California fires. It considers building resistance together with
flame and ember exposure when modeling structure survival.

**Why I selected it:** It gives the shortlist a multi-fire empirical basis and helps
organize features into what a house is exposed to and how susceptible it is.

**Focus on:**

- Which features represent exposure, structure characteristics and neighborhood context?
- Which inputs came from post-fire inspection or reconstruction?
- How were training, tuning and testing performed across the fires?

**Produce after reading:** A two-column feature list: available at forecast time versus
available only afterward. This is an audit for our proposed experiment, not a criticism
of using retrospective data for the paper's own question.

**Limit:** A pooled five-fire analysis is not automatically a test on an unseen fire.
Predictive associations also do not establish causal protection from an intervention.

## 3. WUI-CAST: the closest match to the professor's objective

**Wang, Wang and Zhou (2026), WUI-CAST: Real-Time Forecast Updating for Partially
Observed Wildland-Urban Interface Fires.** arXiv v1 preprint, under review in the local copy.

[Local PDF](3_WUI_CAST.pdf) | [Preprint source](https://arxiv.org/abs/2610.24553)

**Simple summary:** WUI-CAST updates building-state probabilities as sparse reports arrive.
Its retrospective Camp Fire demonstration compares predictions with and without these
updates, including two short forecasts scored against subsequently reported buildings.

**Why I selected it:** This is the closest active-fire building-risk study in our collection.
It should shape the comparison with prior work and help prevent an overly broad novelty claim.

**Focus on:**

- Sections 2.2 and 3.5: building states, observation assumptions and evaluation.
- Section 4.2/Table 4: reports scored before use versus agreement with already used reports.
- Section 5.3: reporting delays, building differences and generalization limitations.

**Produce after reading:** Draw the observe-update-forecast loop. Write which information
EmberEstimate could actually provide at each step, then identify one testable extension.

**Limit:** It is a single-event preprint proof of concept. A new report may describe an
earlier ignition, and affected-state probability is not the same as eventual destruction.

## 4. Neighborhoods as fuel: use it to choose meaningful features

**Young et al. (2025), Modeling Neighborhoods as Fuel for Wildfire: A Review.**
Published review in Fire Technology.

[Local PDF](4_Neighborhoods_Review.pdf) | [Published source](https://doi.org/10.1007/s10694-025-01773-3)

**Simple summary:** The review compares features associated with loss, vulnerability
assessments and neighborhood fire-spread models. These approaches do not consistently
represent the same building features, and scalable data remain limited.

**Why I selected it:** One focused overview can supply context that would otherwise require
several separate foundational readings. It helps explain why a measurable feature belongs
in our model.

**Read selectively:** Section 3 for feature/model comparisons and Section 4.1 for data
sources. Use the reference list only when a specific feature needs more evidence.

**Produce after reading:** A short feature wishlist with a source and a pre-fire availability
check for each item. Mark unobservable properties as unknown rather than inferring them
confidently from roof imagery.

**Limit:** This is an organizing review, not a validated forecasting algorithm to reproduce.

## 5. Spatial and temporal validation: use it before experiments

**Roberts et al. (2017), Cross-validation strategies for data with temporal, spatial,
hierarchical, or phylogenetic structure.** Published methods review in Ecography.

[Local PDF](5_Validation_Guide.pdf) | [Published source](https://doi.org/10.1111/ecog.02881)

**Simple summary:** Random splits can misrepresent predictive error when observations
share location, time or a group. The authors explain why validation must match the intended
use and discuss the tradeoffs of blocking related observations.

**Why I selected it:** Nearby houses and repeated forecasts make this directly relevant
to the credibility of EmberEstimate's results, even though it is not a wildfire paper.

**Read selectively:** Table 1, Figure 2 and the guidance on dependence and block selection.

**Produce after reading:** A split diagram keeping every snapshot of a house together,
accounting for shared imagery, and reserving entire fires for an unseen-fire claim.
Choose separation based on the dependence in our inputs, not a convenient grid size alone.

**Limit:** The paper supplies general principles; we must justify their application to
our data. Spatial separation within one fire is not evidence of transfer to another fire.

## Decisions for all 15 downloaded readings

Original numbers are retained so each decision can be traced to the existing collection.
The notes below explain marginal value for the current stage, not whether a paper is good
or bad. Details and sources remain in the [full guide](../READING_GUIDE.md).

| Original no. | Reading | Decision now | Reason |
| --- | --- | --- | --- |
| 01 | Cohen: home ignitability | Reference later | Valuable physical foundation; the selected review gives broader feature context in the five-reading budget. |
| 02 | Young: neighborhoods as fuel | Selected sections | Best single organizing overview for structure features, spread-model inputs and data availability. |
| 03 | WUI-CAST | Core | Closest match to updating individual-building risk during an active incident. |
| 04 | California structure risk | Core | Combines multi-fire empirical evidence with building vulnerability and reconstructed exposure. |
| 05 | Palisades GeoAI | Core | Closest practical static reproduction candidate for the current study area. |
| 06 | NIST Camp Fire timeline | Reference later | Essential when reconstructing timing evidence, but a 421-page report is not an efficient core model reading. Revisit the relevant sections if timed ignition becomes the target. |
| 07 | Roberts: validation | Selected sections | Supplies distinct guidance on dependent data and testing the claimed generalization. |
| 08 | Syphard/Keeley: structure-loss factors | Reference later | Useful inspection bias and hardening evidence; overlaps the selected empirical paper and review for this first pass. |
| 09 | Syphard: housing arrangement | Reference later | Useful neighborhood context; related features are already introduced by the selected studies. |
| 10 | FARSITE | Reference later | Detailed landscape spread-model mechanics; building-outcome formulation and data come first. |
| 11 | WRF-SFIRE | Reference later | Atmosphere-fire coupling is a substantial specialist direction, not needed to establish the first building-risk baseline. |
| 12 | Fire-EnSF | Reference later | Useful perimeter updates; WUI-CAST is the more direct incident-time building-risk reading. |
| 13 | xBD | Reference later | Supports post-disaster imagery assessment rather than the primary future-risk target. |
| 15 | Guo: calibration | Reference later | Important when implementing probability calibration; general neural-network methods add less immediate task context than the chosen five. |
| 16 | Jain: broad wildfire ML review | Reference later | Broad orientation with considerable overlap; the focused studies reduce reading effort for this question. |

DamageMap (original no. 14) has no downloaded PDF and is not counted among these 15
full-text comparisons. Its available description concerns post-fire assessment, so it
does not replace one of the five selected active-fire research readings.

## What these readings should lead to

Use the three core papers for three distinct parts of the proposal:

- **Palisades:** a reproducible static comparison model.
- **California structure risk:** a defensible organization of building and exposure inputs.
- **WUI-CAST:** the incident-time update question and closest prior-work comparison.

The two focused readings support feature choice and evaluation. They do not add two more
model-building projects.

A candidate study question is: **Does adding time-available incident observations and
weather forecasts improve individual-house destruction predictions on held-out fires,
compared with a model using only pre-fire conditions?**

This is a proposed study question, not a verified novelty claim. The reading selection
does not adopt a new experiment protocol, clear data rights or establish model performance.
