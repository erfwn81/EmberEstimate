# Preliminary structural-loss method

Software is implemented; actual LA dollar-loss validation is **not yet measured**.
No end-to-end dollar predictor or insurance claim estimator is trained.

For probabilities p and class-specific structural damage-ratio assumptions r,
E[r] = sum(p[c] × r[c]); E[loss] = replacement cost × E[r]. All probabilities must be
finite, nonnegative and sum to one. Cost is ordered nonnegative lower/central/upper.
The source, price vintage and missing-attribute reasons are carried in every output.

## Hypothetical ratio table

| Class | Lower | Central | Upper | Applicability / source |
|---|---:|---:|---:|---|
| No visible damage | 0.00 | 0.00 | 0.10 | Fictional sensitivity only |
| Affected | 0.00 | 0.05 | 0.20 | Fictional sensitivity only |
| Minor | 0.05 | 0.20 | 0.50 | Fictional sensitivity only |
| Major | 0.20 | 0.55 | 0.85 | Fictional sensitivity only |
| Destroyed | 0.50 | 0.95 | 1.00 | Fictional sensitivity only |

These analyst-selected values have no empirical calibration and apply to no asserted real
structure type. They are not inferred from DINS percentage categories. The no-visible-damage
upper bound illustrates possible unseen damage; it is not an empirical probability or ratio.
The five-class demonstration does not create a DINS/xBD monetary crosswalk.

## Uncertainty

Each probability can vary within p[c] ± epsilon, clipped to [0,1], while the vector still sums
to one. Min/max expected ratios over this bounded simplex are computed by allocating remaining
probability mass to low/high ratios. Use lower ratios and lower cost for the lower scenario;
upper ratios and upper cost for the upper scenario. Central expectation uses the original p
and central ratios/cost. Missing cost produces null estimates and a missing-cost flag, not zero.
Missing/uncertain building attributes must be represented through wider cost bounds or missing
cost, never silently imputed as observed area/type.

Intervals are sensitivity envelopes, **not confidence or credible intervals**. They do not
capture every correlated model error, systematic label error, construction characteristic,
foundation/debris-removal cost or hidden interior failure. Aggregate bounds are sums of
building scenario bounds, with no independence assumption. Duplicate building IDs fail
aggregation; missing-cost buildings are counted separately and excluded from the subtotal.

## Sources and vintages

ORNL/FEMA footprint area is ground-plan area, not total floor area or building value. NSI is
a modeled point inventory, not authoritative building identity. The official USACE
[2022 FAQ](https://www.hec.usace.army.mil/confluence/nsi/technicalreferences/2022/frequently-asked-questions)
uses 2021 price levels and depreciated values; the
[2026 FAQ](https://www.hec.usace.army.mil/confluence/nsi/technicalreferences/2026/frequently-asked-questions)
describes approximately August 2025 costs and both replacement-new/depreciated concepts.
No NSI or assessor record is used as a measured LA replacement cost here. Release terms,
identity, valuation concept, floor area, occupancy, stories and price year need verification.
Market/land value, assessed improvement value, replacement cost, depreciated value, contents
and insurance payout are separate concepts. Do not scrape restricted property sites.

## Reproduction and exact demonstration

Run `.venv/bin/python scripts/loss_sensitivity.py` for nine hypothetical scenarios in
reports/loss/sensitivity_analysis.csv. Base probabilities are [0.1,0.1,0.1,0.2,0.5]; base
cost interval is [$300,000,$500,000,$800,000], multiplied by 0.6/1.0/1.6; probability radius
is 0.0/0.1/0.2. The central expected ratio is 0.61, hence the base central expected loss is
$305,000. This is arithmetic on fictional inputs, not an estimate of a real LA property.

Tests cover normalization, missing/zero cost, interval ordering, uncertainty widening,
extreme ratios, duplicate prevention and deterministic aggregation. Domain-expert cost and
damage-ratio calibration plus independent loss outcomes are required for a validated method.
