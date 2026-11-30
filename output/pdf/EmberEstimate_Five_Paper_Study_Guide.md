# EmberEstimate - Five-Paper Research Study Guide

Prepared 29 November 2026. Editable text companion to the PDF.

## Page 1: EmberEstimate

Five papers, explained for your research project

**Purpose:** A detailed, plain-language companion to the five selected readings. Three core studies explain the starting model, empirical evidence and active-fire updates. Two supporting reviews explain feature choice and credible evaluation.

### Your central research question

During an ongoing wildfire, can information available now improve predictions of which individual houses will eventually be destroyed? Can that improvement transfer to a fire the model has not seen?

### Read in this order

| Reading | Role | Pages |
| --- | --- | --- |
| 1. Palisades GeoAI | Static starting model | 5-7 |
| 2. California structure risk | Building and exposure evidence | 8-9 |
| 3. WUI-CAST | Forecasts that update during a fire | 10-12 |
| 4. Neighborhoods as fuel | Feature and data framework | 13-14 |
| 5. Validation review | Trustworthy testing | 15-16 |

Start with pages 2-4 for essential concepts. Finish with the comparison, project plan and reading worksheet on pages 17-19. Full source references and access links are on page 20.

Prepared for your discussion with Professor Homayoun.
29 November 2026

This is an original study guide, not the original articles or an independent reproduction of their results. It covers the five-paper shortlist, not all 15 downloaded readings. Reported findings are distinguished from proposed uses in EmberEstimate.

Source focus: Based on the five local full-text versions listed on page 20.

## Page 2: What you are trying to predict

One project question; three connected stages.

Before: describe susceptibility -> During: update future risk -> After: verify what happened

The middle stage is the proposed research focus. The other stages supply inputs and outcome evidence.

### Before a fire: establish the conditions

Building arrangement, vegetation, terrain and documented construction characteristics describe susceptibility under specified exposure. These features help distinguish houses, but they do not tell you where a particular incident will move next. A model of exposed inspected houses also does not automatically estimate annual risk for every home in a city.

### During a fire: add the changing situation

A forecast uses a defined issue time. Current fire observations, already issued weather forecasts and permitted simulation outputs may change the estimated risk. Define the eligible houses and their current-state evidence: a house that has already burned should not count as a successful prediction of future destruction.

### After a fire: measure the outcome

Inspections and post-fire imagery can establish damage outcomes. They do not automatically establish exact ignition times. Unknown or uninspected houses are not safe-house labels. For a first study, eventual destruction is usually a more supportable target than ignition within a specific number of hours when timing evidence is missing.

**The information clock:** For every input, record both observation time and availability time. A measurement captured at 09:00 but delivered at 11:00 cannot inform a 09:30 forecast. The final perimeter, later observed weather and post-fire target imagery cannot silently enter an earlier prediction.

Source focus: Project framing informed by [1]-[5]; timing and target rules are EmberEstimate recommendations.

## Page 3: The vocabulary behind the papers

Understand the role of each component before studying equations.

| Term | Meaning for this project |
| --- | --- |
| Exposure | What reaches a house: flames, radiant heat or embers, with some intensity and duration. |
| Susceptibility | How the house and its surroundings respond to that exposure. |
| Outcome | What the label measures: destruction, any damage, ignition or another defined state. |
| Baseline | A deliberately simple comparison that a proposed method should improve upon. |
| Feature | An input measurement, such as nearby building count or an issued wind forecast. |
| Generalization | Performance outside the examples used to choose and fit the method. |
| Hindcast | A replay of a historical incident under a specified information cutoff. |

### Logistic regression and XGBoost

Logistic regression combines inputs into a score and converts it to a probability between zero and one. It is a useful interpretable starting point. XGBoost combines many decision trees and can represent nonlinear patterns and interactions. Greater flexibility does not guarantee better performance on a new incident.

### Prediction is different from explanation

A model can use a variable successfully without establishing why an intervention would work. SHAP describes how inputs contribute to a model prediction. A coefficient or SHAP pattern does not by itself show what would happen if a homeowner changed that feature.

**A useful distinction:** Two similar houses can face different exposure as wind and the fire evolve. Two houses with similar exposure can have different susceptibility. EmberEstimate needs a defensible way to represent both.

Source focus: Conceptual synthesis of [1], [2] and [4]; terminology is simplified for this guide.

## Page 4: Read the metrics correctly

A good ranking, a good threshold and reliable probabilities are different achievements.

| Measure | Question it answers | What to watch |
| --- | --- | --- |
| ROC-AUC | Does the score usually rank a positive case above a negative? | It is not the fraction of houses classified correctly. |
| Precision | Among flagged houses, how many meet the outcome? | Depends on the chosen threshold or ranking budget. |
| Recall | Among true positive cases, how many are flagged? | Needs a well-defined, adequately observed positive population. |
| PR-AUC / average precision | How does precision change across recall levels? | Depends strongly on positive prevalence and evaluation design. |
| Brier score | How close are probabilities to binary outcomes? | Lower is better; inspect calibration and population context too. |
| Calibration | Do predicted probabilities agree with observed frequencies? | Good ranking alone does not establish this. |

**Worked example - fictional numbers:** Suppose 1,000 eligible houses include 40 future destroyed houses. Your highest-risk 100 houses contain 30 of those 40. Recall is 30/40 = 75%; precision is 30/100 = 30%. An always-negative classifier would have 96% accuracy while missing every destroyed house. These are teaching numbers, not EmberEstimate results.

### Why the papers cannot be ranked by headline scores

A destruction classifier, a ranking of newly reported affected buildings and a map of fire extent have different targets. Their populations, information cutoffs and validation splits also differ. Do not compare an accuracy percentage with ROC-AUC or treat either as evidence of a live, calibrated house-risk service.

Source focus: Metric definitions and example are explanatory material; source-specific measures appear in the chapters.

## Page 5: Palisades GeoAI

A practical static baseline for the same general study area.

Source: Farajpoor and Narimani (2026). Published in Frontiers in Sustainability. The analysis uses 12,081 inspections, including 9,883 inspected residential structures; 5,566 of the residential structures were destroyed. [1]

### Question and study population

The study asks how pre-fire environmental conditions and built form relate to observed residential destruction in the 2025 Palisades Fire. The analytical unit is an inspected structure linked to geospatial predictors. This is a selected inspection frame, not a complete census of every potentially exposed residential parcel.

### Inputs and neighborhood scales

Feature families include terrain and distance to wildland fuel; vegetation, moisture, temperature and fuels; and building/road context. Raster features are summarized around each structure at several supports, including an immediate disk and wider rings. Neighborhood summaries let the analysis represent context beyond the roof itself.

| Model block | What it adds |
| --- | --- |
| M0 | Terrain and distance to wildland fuel |
| M1 | M0 plus environmental variables |
| M2 | M0 plus built-environment variables |
| M3 | All predictor families |

### How the models are fitted

The authors compare logistic regression with XGBoost, using tuning within training folds. Median imputation and scaling are fitted within each outer training set. The logistic specification prunes correlated inputs, while the tree model retains a larger feature dictionary. These choices affect what model explanations mean.

Source focus: [1] Abstract; sections 2.4-2.5; PDF pages 1, 7-9.

## Page 6: What the Palisades results show

The evaluation design changes the apparent predictive skill.

The primary spatial evaluation groups structures by 1 km grid cells. The paper also reports random cross-validation as an interpolation benchmark. The following values are the reported mean ROC-AUCs for the integrated M3 models, not results produced by EmberEstimate. [1]

| M3 learner | Random CV | Spatial CV |
| --- | --- | --- |
| Logistic regression | 0.798 | 0.756 |
| XGBoost | 0.921 | 0.753 |

### Interpret the comparison

With random splits, the flexible model looks substantially stronger. Under spatial blocking, the two mean ranking scores are similar. This supports using a simple model as a serious baseline and shows that evaluation can matter as much as algorithm choice. Similar means are not a formal proof that the learners are equivalent.

### Feature associations require context

Neighborhood building count is prominent, and moisture and vegetation signals depend on the model specification. Correlated predictors can change the interpretation of an individual coefficient. A positive association for a greenness measure is not a general instruction to remove vegetation, and a feature attribution is not an intervention effect.

**Important limitation of the spatial split:** Cells assigned to different folds can be adjacent. Grouping a 1 km cell prevents its houses from being split across folds, but does not guarantee a 1 km train-test gap or non-overlapping feature neighborhoods. Spatial validation within one fire also does not establish transfer to another fire.

### Probability quality

The authors examine calibration and report that logistic regression can have favorable probability diagnostics. Their calibration regressions diagnose held-out predictions; they are not an automatic recalibration of every score. Ranking and probability reliability should be assessed separately.

Source focus: [1] Section 2.5; Table 4A, PDF page 12; discussion of validation and interpretation.

## Page 7: How to use this paper

Borrow the experimental structure before adding complexity.

### What it contributes to your project

This is the most concrete starting point for a static building-loss pipeline in the selected study area. The linked code and data can support a reproduction exercise after their provenance and intended-use terms are checked. A successful reproduction would establish understanding and reproducibility, not a new forecasting contribution.

### A proposed adaptation

- Define a residential population and preserve the original inspection categories before mapping to a binary destruction label.

- Construct dated pre-fire building, neighborhood and environmental features. Keep uncertain building associations visible.

- Fit logistic regression and XGBoost with the same cases and splits. Fit preprocessing and tuning only on development data.

- Then add incident-time inputs to the same eligible cases to measure their incremental value.

**A decision to make before experiments:** If Palisades is used to tune features, select models or reproduce data-dependent choices, it becomes development or replication data. It cannot simultaneously be an untouched final evaluation fire. Choose the roles of fires before inspecting new experimental results.

### Questions to answer while reading

Why are neighborhood supports needed? Which measurements truly predate the event? What changes when the model is tested across space? How much of the building-count signal could represent unmeasured exposure or shared neighborhood conditions?

### Your one-page output

Write the proposed target and population, five candidate inputs, the simplest baseline, and the split unit. End with one sentence describing what dynamic observations would add. Keep post-fire target imagery and final damage maps out of the forecast inputs.

Source focus: Interpretation and project proposals based on [1]; these steps are not findings reported by the paper.

## Page 8: California structure risk

An empirical link between house characteristics and fire exposure.

Source: Zamanialaei et al. (2025), Nature Communications. The study examines Tubbs (2017), Thomas (2017), Camp (2018), Kincade (2019) and Glass (2020), alongside broader inspection analyses. [2]

### The central question

What combination of exposure, structure arrangement and building characteristics helps explain survival or loss? The study joins inspections, remotely sensed context and fire reconstruction rather than treating a building as an isolated image crop.

| Feature family | Examples and interpretation |
| --- | --- |
| Structure / hardening | Roof, eaves, vents, siding, windows and construction age describe aspects of the building. |
| Neighborhood | Structure separation and arrangement describe nearby potential fuel and shared setting. |
| Vegetation separation | Measures of clearance/context describe part of the immediate surroundings. |
| Fire exposure | Reconstructed flame and ember measures describe conditions reaching structures. |

### Modeling approach

The authors compare several tabular classifiers, including logistic regression, random forest, CatBoost and XGBoost. The methods describe a stratified 80/20 split and cross-validation for tuning, with imputation, encoding and scaling as appropriate. SHAP is used to interpret model predictions.

### A useful conceptual contribution

Susceptibility and exposure are complementary. The same construction may survive mild exposure yet fail under stronger exposure. A neighborhood variable may describe both a physical propagation pathway and a shared environmental context. Neither role should be assumed from a predictor name alone.

Source focus: [2] Abstract; methods on risk factors, preprocessing and classifiers; PDF pages 1, 9-10.

## Page 9: What to take from the multi-fire study

Feature organization is valuable; availability and transfer still need testing.

### Reported findings, in plain language

The paper emphasizes structure spacing and the combined role of flame/ember exposure, hardening and surrounding clearance. The relative importance of factors varies among incidents. That variation is a reason to investigate interactions and transfer rather than search for a single universal predictor of destruction. [2]

### Why the data need careful interpretation

Inspection attributes may be missing, unevenly collected or observed after the outcome. Reconstructed exposure is useful for retrospective scientific analysis, but it is not automatically an input available during the historical incident. Imputation fills a modeling requirement; it does not create new field measurements.

**What the evaluation does and does not establish:** The methods include stratified record splitting and cross-validation. Pooling data from five fires does not by itself mean a whole fire was withheld from all development. A claim about a new fire needs an explicit event-held-out design.

### An EmberEstimate feature audit

- Put every candidate input into one of three groups: known before the fire, updated and available by issue time, or known only afterward.

- For dynamic exposure, define how it would be estimated from contemporaneous observations or a forecast, rather than using the completed reconstruction without qualification.

- For hardening attributes, document the actual source. Ordinary overhead RGB imagery may not reveal vent screens, eave details or wall materials reliably.

### Your reading output

Create a feature list with four columns: physical role, measurement source, availability time and uncertainty. This paper supplies a way to organize the list, not permission to claim that changing a SHAP-important feature will cause a specific loss reduction.

Source focus: [2] Results/discussion and methods; availability audit and transfer design are EmberEstimate recommendations.

## Page 10: WUI-CAST: the update idea

The closest selected study to forecasting during an active fire.

Source: Wang, Wang and Zhou (2026), arXiv v1 preprint. The local copy is marked under review. Its main demonstration is a retrospective Camp Fire case. [3]

### Why a static map is not enough

As an incident evolves, the location of burning fuel and structures changes the exposure of other houses. A forecast initialized once can drift. New field or remote observations can help update the system, but they are sparse and may be uncertain.

Predict fire state forward -> Receive available observations -> Update state probabilities -> Predict the next interval

An original schematic of the forecast-update concept. It is not a reproduction of a paper figure.

### How buildings are represented

A dynamic Bayesian network describes irreversible progression through four states: Safe, Ignite, Fire and Burned. Ember exposure links landscape and structure processes, while local interactions represent structural propagation. The framework maintains a probability distribution over states rather than asserting that the most likely state is known with certainty.

### How observations change the forecast

Bayesian filtering adjusts the weights of possible evolving fire states according to their compatibility with reports. This can change risk beyond the directly observed building, because different plausible fire pathways imply different future exposure. Updates need not raise risk everywhere; evidence can redistribute it.

**Target distinction:** The case study forms affected probability from Ignite, Fire and Burned states. That quantity differs from a probability of eventual destruction and may include houses already affected. EmberEstimate must define its own target and eligible current-state population explicitly.

Source focus: [3] Sections 2.1-2.4; structural state representation and observation model, PDF pages 3-7.

## Page 11: What WUI-CAST actually tested

Read the denominator and observation timing before interpreting a percentage.

### Three kinds of evidence have different roles

The study uses radar-derived fire extent for perimeter context, time-stamped NIST building reports for updating and short-window scoring, and final inspection outcomes for endpoint reference and controlled experiments. These are not interchangeable forms of ground truth. [3]

### The cleanest forecast-update comparison

Open-loop forecasts propagate without assimilating building reports. Closed-loop forecasts incorporate the reports available at the update, then predict forward. In the two short-window tests below, the new report batch at the evaluation time has not yet been used by the forecast being scored.

| Forecast window, PST | Scored buildings | Open-loop recall | Updated recall |
| --- | --- | --- | --- |
| 08:30-09:00 | 31 unique newly reported | 9/31 = 29.03% | 26/31 = 83.87% |
| 09:00-09:30 | 16 unique newly reported | 0/16 = 0.00% | 7/16 = 43.75% |

These are Recall@10% results: the score asks how many scored reported buildings appear among the highest-risk 10% of candidate houses. They are not the accuracy of forecasting destruction for every house in the community.

### Two further distinctions

- A building first reported in a forecast window may have ignited earlier. Report discovery and delivery can lag the physical event.

- The conditional spatial logarithmic score measures how normalized probability mass is allocated to reported locations. It does not establish absolute building-level probability calibration.

**Read Table 4 by panel:** Panel A evaluates newly reported buildings before their reports are assimilated. Panels B and C include agreement with cumulative observations, including reports already used by the system. Those analyses are useful, but support different claims.

Source focus: [3] Sections 3.5 and 4.2; Table 4, especially panel A; PDF pages 10, 12-14.

## Page 12: What WUI-CAST leaves open

Use the limitations to formulate a specific experiment, not a broad novelty claim.

### The important limitations

The demonstrated case is one historical incident. The implementation does not explicitly distinguish source-specific report reliability or model report delays and missing reports. It also simplifies structural heterogeneity: construction, hardening and local fuel details are not fully differentiated in building state evolution. [3]

Suppression actions and other operational factors add further complexity. Report locations can be clustered and accessibility can affect what gets observed. An apparent change in reported damage can therefore reflect both fire evolution and the reporting process.

### Computational feasibility is only one part of feasibility

The authors report a mean update cycle of about 42 seconds for a five-minute simulation interval on their stated workstation and configuration. This is evidence about that implementation. It does not establish the total delay of a future system collecting observations, checking data quality and delivering forecasts, or performance on your hardware.

**Candidate EmberEstimate experiment:** Hold the cases, forecast cutoffs and comparison method fixed. Vary observation delay, coverage or availability. Ask whether dynamic inputs improve ranking and calibration on an unseen fire relative to a static baseline. This is a proposed experiment; its novelty needs a closer literature comparison.

### A practical path

First understand the observation model and the evaluation target. Do not begin by reproducing every equation. Draw the update loop, identify obtainable inputs, and define how a report is linked to a house. Then decide whether a simpler time-dependent tabular baseline can answer your first research question.

### Your reading output

Write one paragraph separating physical state, observed report and final outcome. Follow it with one testable improvement and the specific data needed to evaluate it.

Source focus: [3] Section 5.3, PDF page 20; experiment and implementation priorities are project recommendations.

## Page 13: Neighborhoods as fuel

A framework for understanding which building features matter and can be measured.

Source: Young et al. (2025), Fire Technology. This is a review that compares empirical features, vulnerability assessments and built-environment fire-spread model inputs. It is not a new building-loss classifier. [4]

### Three approaches that need to connect

| Approach | What it contributes | Question for the reader |
| --- | --- | --- |
| Empirical evidence | Observed or experimentally supported relationships with loss and ignition. | What was measured, and in which exposure setting? |
| Vulnerability indices | A structured way to summarize a home and its immediate setting. | How are features combined or weighted? |
| Spread models | A representation of fire moving through landscape and built fuels. | Which house attributes actually affect model behavior? |

### The review's main message

The features used in these approaches are not consistently aligned. A factor important in observations may be absent or highly simplified in a spread model. Relative importance varies with the data and scale. Building a detailed-looking feature table therefore does not automatically produce a physically complete forecast.

### What a neighborhood adds

Houses can be exposed by nearby vegetation and by other burning structures. Spacing, material arrangement and combustible continuity can matter alongside the properties of an individual building. This provides a reason to consider the neighborhood, while still checking whether a particular measured variable captures the intended mechanism.

**Read selectively:** Use section 3 to connect observed features with indices and model inputs. Use section 4.1 and Table 5 to investigate data sources. Return to individual references only when a specific feature or mechanism needs stronger evidence.

Source focus: [4] Sections 3-4.1; Tables 2-5; conclusion. Local PDF pages 4-17.

## Page 14: Turn the review into a usable feature plan

An original worksheet for EmberEstimate, informed by the review.

### Measure a mechanism rather than only a convenient proxy

A roof outline can help locate a house. It cannot establish whether a vent has an ember-resistant screen. Greenness can describe vegetation condition, but is not a complete measure of flammability. Document what a measurement represents and which important properties remain unknown.

| Candidate feature | Potential role | Availability / quality check |
| --- | --- | --- |
| Nearby building count or spacing | Neighborhood structure and possible propagation context. | Use dated footprints; check missing buildings and shared structures. |
| Vegetation moisture index | Part of environmental condition. | Check observation dates, cloud masking, support scale and seasonal context. |
| Terrain and fuel class | Landscape spread context. | Pin the actual data release and spatial resolution. |
| Roof / vent / wall attributes | Potential susceptibility differences. | Require a documented source; do not invent hidden properties from RGB crops. |
| Current incident exposure | Time-varying hazard around the house. | Needs observations or model outputs available by forecast issuance. |

### Choose scale deliberately

The nearest few meters, a whole parcel and a neighborhood describe different physical settings. A larger buffer may improve prediction by summarizing context, but can blur the mechanism. Neighboring buffers can also overlap, creating dependence that the validation design must address.

### Your reading output

Choose a small initial set of defensible features. For each, write the physical role, measurement source, version/date, support scale and missingness rule. The goal is a credible, auditable baseline, not the maximum number of inputs.

Source focus: Applications are original recommendations informed by [4], especially section 4.1 and Table 5.

## Page 15: Why random validation can mislead

The validation review explains a problem that directly affects geospatial research.

Source: Roberts et al. (2017), Ecography. The review concerns dependent ecological data, but its principles apply to houses sharing location, imagery, incident conditions and repeated observations. [5]

### What independence means here

Training and test rows can be different while sharing much of the information that makes them predictable. Nearby houses may share vegetation, weather and image pixels. Multiple snapshots of the same house share its identity and final outcome. A random row split can therefore answer an easier question than the project intends.

### Interpolation and extrapolation

Interpolation asks about cases within familiar conditions. Extrapolation asks about new settings or combinations of features. A model that works among nearby sampled houses may fail in another incident with different winds, buildings or fuels. The validation design should represent the use being claimed.

| Proposed claim | Relevant kind of evaluation |
| --- | --- |
| Predict additional sampled houses within familiar incident conditions. | A within-event design, with spatial and shared-input dependence addressed. |
| Transfer to a new wildfire. | Withhold entire incidents from model selection and final testing as appropriate. |
| Forecast at a future issue time. | Enforce the information cutoff and keep related snapshots grouped. |

**Blocking has tradeoffs:** Blocks can reduce dependence but also make training and testing conditions more different or leave too little training data. A lower blocked score is not automatically the only correct score for every purpose. State which deployment question the split is meant to represent.

Accounting for correlation inside the fitted model does not remove the need to evaluate it properly. Model structure and validation design solve related but different problems.

Source focus: [5] Table 1, dependence discussion, Boxes 1-4 and guidance; local PDF pages 1-14.

## Page 16: Design the test before selecting the model

A worked plan for EmberEstimate, not a prescribed split from the paper.

### 1. Set the grouping rules

Keep every snapshot of a house in one assigned group. Account for overlapping crops and shared neighborhoods. For a new-fire claim, event membership is a central grouping variable. If the same physical building appears in multiple records or incidents, audit identity overlap as well.

### 2. Separate development from the final test

Use development data to select features, tune models, choose ranking thresholds and fit calibration. Reserve the final evaluation incidents before these choices. A fire used repeatedly to inspect errors or choose a method has become part of development, even if the code still names it test.

**Illustrative split - fictional event names:** Use incidents A and B for development with appropriate internal grouped validation. Keep incident C untouched for the final comparison. Compare the static and dynamic models on the same eligible houses and issue times in C. This example describes the logic; three incidents alone do not guarantee a precise estimate of transfer performance.

### 3. Keep preprocessing inside the split

Learn imputation, scaling, feature selection and any calibration only from the relevant training/development partition. Check that geographical feature neighborhoods and source image footprints do not quietly bridge the intended separation.

### 4. Report the limits of the evidence

Show results and counts by fire and issue time, not only a pooled mean. Repeated rows from one building are not independent trials. With few evaluation incidents, uncertainty about transfer remains substantial; resampling individual houses cannot magically create independent fires.

### Your reading output

Draw a diagram containing the split unit, development incidents, tuning loop, information cutoff and untouched final test. Use Table 1 and Figure 2 to justify those choices rather than copying a block size without regard to the data.

Source focus: Project recommendations applying [5], particularly Table 1, Figure 2 and the blocking workflow.

## Page 17: How the five papers fit together

They contribute different parts of a research design, not five competing ready-made systems.

| Reading | Main contribution here | What it does not establish |
| --- | --- | --- |
| Palisades GeoAI [1] | A static geospatial baseline and a spatial-validation example. | Live forecasts or transfer beyond the single event. |
| California structure risk [2] | A multi-fire feature framework combining vulnerability and exposure. | That reconstructed inputs existed at forecast time or that a whole fire was withheld. |
| WUI-CAST [3] | Building-state forecast updates under sparse reports. | Universal operational readiness or calibrated eventual-destruction probabilities. |
| Neighborhoods review [4] | A bridge between empirical features, assessments and models. | A fitted algorithm or measured performance for your data. |
| Validation review [5] | Principles for testing the intended generalization. | A universal block size or a wildfire-specific protocol. |

### A coherent candidate study

Start with a static comparison inspired by [1] and inputs organized using [2] and [4]. Add incident observations and issued weather forecasts under an explicit information clock. Evaluate whether they improve predictions using the update perspective in [3] and the split principles in [5].

**A claim worth testing:** Does time-available dynamic information improve ranking and probability reliability for eventual residential destruction on unseen fires, compared with a static baseline? This is a candidate study question. It is not yet a demonstrated result or a verified literature gap.

The sources already include directly related building-risk work. A contribution needs to specify what is new: for example, a stronger transfer evaluation, realistic latency tests or better handling of uncertain inputs. Adding a complex model alone is not enough to establish novelty.

Source focus: Cross-paper interpretation and proposed research design based on [1]-[5].

## Page 18: A defensible first experiment

Proposed next steps after advisor agreement and data-readiness review.

### Define the task before training

Choose the residential population, eventual-destruction label, issue times and evidence of current state. Preserve original damage categories and unknown outcomes. If the goal changes to ignition within a fixed horizon, obtain credible ignition intervals and revise the protocol before making that claim.

### Build an information-aware table

Represent one building at one forecast issue time per row. Include source/version, observation and receipt times, static features, available dynamic observations, forecast cycle/lead time, outcome and uncertainty flags. Define the region from information available then, not the final perimeter.

### Compare a short sequence of models

| Comparison | Purpose |
| --- | --- |
| Training-population prevalence | Establish a minimal probability benchmark. |
| Distance plus available wind | Test a simple incident-context ranking. |
| Static logistic / XGBoost | Measure skill from pre-fire house and neighborhood information. |
| Static plus dynamic inputs | Isolate the extra value of incident observations and issued forecasts. |

### Freeze choices, then evaluate

Use the same eligible cases, cutoffs and targets for model comparisons. Report ranking, fixed-budget recall/precision, missed outcomes, false alarms, Brier score and reliability. Examine delays, missing observations and complete update time. Keep the final incident test outside tuning.

**Current project boundary:** The existing accepted imagery pilot is not a balanced forecasting dataset. A new data route needs its own quality, provenance, temporal and intended-use review. This study guide does not change the current experiment protocol, train a model or establish predictive performance.

Source focus: Original implementation recommendations informed by the five readings and existing project documentation.

## Page 19: Prepare for your next meeting

Turn the summaries into a small set of concrete research decisions.

### After each core paper, write four short answers

- Task: What exactly is predicted, for which houses and at what time?

- Information: Which inputs are observable by the issue time, and which are retrospective?

- Evidence: Which cases are genuinely held out, and which population does the score describe?

- Contribution: What can EmberEstimate test beyond this paper, and what additional data would that require?

### A one-page advisor brief

| Decision | What to bring |
| --- | --- |
| Outcome | An explicit choice between eventual destruction, any damage and timed ignition. |
| Eligible population | Residential type, region and treatment of unknown current state. |
| Information clock | Two or three feasible historical forecast cutoffs and documented availability. |
| Fire roles | Which events are development, validation and untouched final evaluation. |
| Baseline and addition | A simple static model and the specific dynamic source being tested. |
| Contribution and limit | One hypothesis, its closest prior work, and the largest unresolved data issue. |

**Suggested draft research question:** During an ongoing wildfire, does adding incident information available at forecast issuance improve individual-house destruction forecasts on unseen fires relative to pre-fire features alone?

If reliable timing evidence is absent, discuss that constraint directly rather than relabeling final damage as a timed forecast. If dynamic observations cannot be reconstructed, a strong static replication and documented feasibility study can establish the next justified step.

Source focus: Original reading worksheet and advisor-discussion prompts for EmberEstimate.

## Page 20: Sources for the guide

Numbers [1]-[5] refer to these specific local reading versions.

[1] Farajpoor, P., and Narimani, M. (2026). Explainable GeoAI for urban wildfire structure loss: vegetation and built environment in the 2025 Palisades Fire. Frontiers in Sustainability 7:1975724. Published article, 21 PDF pages.
doi.org/10.3389/frsus.2026.1975724

[2] Zamanialaei, M., et al. (2025). Fire risk to structures in California's Wildland-Urban Interface. Nature Communications 16:8041. Published article, 13 PDF pages.
doi.org/10.1038/s41467-025-63386-2

[3] Wang, C., Wang, N., and Zhou, Y. (2026). WUI-CAST: Real-Time Forecast Updating for Partially Observed Wildland-Urban Interface Fires. arXiv:2610.24553v1. Preprint, 22 PDF pages; the local version is marked under review.
arxiv.org/abs/2610.24553

[4] Young, B. A., Thompson, M. P., Moran, C. J., and Seielstad, C. A. (2025). Modeling Neighborhoods as Fuel for Wildfire: A Review. Fire Technology 61:5049-5071. Published review, 23 PDF pages.
doi.org/10.1007/s10694-025-01773-3

[5] Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography 40:913-929. Author-hosted full-text copy, 17 PDF pages.
doi.org/10.1111/ecog.02881

### Optional implementation resources

Palisades analysis code and its data archive; California multi-fire analysis code. Availability is not a claim of independent reproduction or blanket permission for every input.

Reading versions and local SHA-256 hashes are recorded in the project's papers to read/download_manifest.json. The guide uses original prose and explanatory diagrams. Numbers labeled reported describe the source study; fictional examples and EmberEstimate recommendations are explicitly marked. No paper figures or full articles are reproduced.

Source focus: Bibliographic records and the downloaded full-text versions; guide prepared 29 November 2026.
