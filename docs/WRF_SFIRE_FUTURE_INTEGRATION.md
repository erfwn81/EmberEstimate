# Future WRF-SFIRE integration — design only

No coupling, adapter, simulator run or separate WRF-SFIRE repository change is implemented.
The foundational coupled-model reference is
[Mandel, Beezley and Kochanski (2011)](https://doi.org/10.5194/gmd-4-591-2011).
Its wind/fire/heat feedback motivates careful scenario provenance; it does not validate a
building-damage or economic-loss model. Pin the actual future WRF/SFIRE version before
selecting NetCDF variable names, units and physical definitions.

```mermaid
flowchart LR
  subgraph Post_event[Post-event observations]
    I[Observed paired imagery] --> D[Visible damage probabilities]
    D --> L[Preliminary structural-loss scenarios]
  end
  subgraph Pre_event[Pre-event scenarios]
    W[WRF-SFIRE ensemble] --> E[Simulated building exposure]
    E --> V[Calibrated vulnerability model]
    V --> F[Possible future damage and loss]
  end
```

## Proposed data contract

| Physical quantity | Proposed representation and validation |
|---|---|
| Fire arrival | Seconds since scenario start, explicit unburned/missing sentinel, ensemble/run ID |
| Rate of spread | m/s, fire-grid coordinates and time support |
| Sensible/latent heat flux | W/m² with averaging period, surface/atmosphere distinction |
| Fireline intensity if available | kW/m with documented derivation; not interchangeable with heat-flux density |
| Wind | Direction convention, m/s, height/staggering and UTC/scenario times |
| Terrain | Elevation, vertical datum, slope/aspect and source resolution |
| Fuel | Category system/version, fuel properties and moisture initialization |
| Geometry/time | Native WRF projection, grid/subgrid mapping, calendar, scenario clock and CF-style metadata |

Variable names are version-dependent and must be verified from actual simulator outputs.
Do not silently rename heat flux to intensity or infer unburned from missing values.

## Spatial and temporal linkage

Transform both domains through documented CRS/datum operations. Fire/atmospheric grids may
be far coarser than building imagery; interpolation cannot invent building-scale physics.
Retain cell-to-footprint overlap fractions and exposure envelopes, not only nearest-cell
values. Validate terrain/height shifts and staggered-grid wind interpolation. Distinguish
instantaneous maxima, time-integrated flux, duration above a threshold and arrival timing.
Scenario time is not an observed ignition/inspection/image timestamp. Synchronize UTC,
calendar, time zones and assessment cutoff; prevent use of future observations.

## Vulnerability and validation

A future vulnerability model could condition on simulated exposure, wind, terrain/fuel and
verified building characteristics. EmberEstimate post-event probabilities can be an uncertain
observation for comparison, never a perfect target or a circular validation truth source.
Needed evidence includes historical hindcasts, weather/fuel observations, reliable arrival/
perimeter measurements, independent building inspections, structure attributes and legitimate
replacement-cost data. Reserve entire fires for validation; calibrate exposure-to-damage and
damage-to-loss separately. Validate probability calibration and severe-damage errors, not only
pixel/perimeter overlap. Include building-to-building spread and ember processes only where
supported by the chosen simulator and calibration data.

Ensemble weather, ignition, fuels, numerical resolution and vulnerability assumptions yield
scenario uncertainty. They do not automatically define calibrated future-loss probabilities.
Carry source/QC/rights flags, unknown structures and unresolved cost intervals. Compare
against observed damage with date/coverage/identity uncertainty, avoiding leakage from the
same labels used to train either component.

## Computational and decision limits

WRF-SFIRE ensembles may need CPU clusters and large NetCDF storage; measure wall time,
memory and energy for the actual domain/resolution/version. Compact GPU image inference
cost is a separate budget and does not demonstrate forecast feasibility. Cache validated
exposure summaries with run hashes; do not launch simulation from the review app by default.

Simulated exposure is not observed damage. Future losses are conditional scenario outcomes,
not engineering findings, insured losses or final claim settlements. Implementation requires
a separately authorized project phase, domain-expert review and independent validation.
