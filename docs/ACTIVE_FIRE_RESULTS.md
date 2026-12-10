# Phase 4 — active-fire building-risk forecasting: results

Branch `codex/active-fire-forecasting-app`. Three registered studies, newest first:
**revision 7** (2026-12-10: class-balanced pooled model, Camp tested once), **revision 4**
(2026-12-10: ten development fires, Mountain tested once) and **revision 3** (2026-11-30:
Palisades development, Eaton tested once), all in docs/PREREGISTERED_EVALUATION_PROTOCOL.md. Raw outputs are local: `reports/active_fire/*.json`
(git-ignored by the repository rule) and `data/active_fire/` (data, predictions, models).

# Revision 7 — class-balanced pooled model, tested once on Camp (2026-12-10)

Protocol revision 7 was registered in `d382fd8` before any Camp input was downloaded.
Amendment 1 (detection attribution, D047) was committed in `505d262` and the development
results (D048) in `d397a22`, both before Camp was scored. Camp was scored once at
2026-12-10 19:04 UTC (`scripts/active_fire/camp_test.py`; the lock is
`reports/active_fire/camp_test.json`). Development outputs:
`reports/active_fire/v7_development_{regional,inspected}.json`.

## Answer in one paragraph

The new model beats last round's model on the fires it was chosen on, but the lead did not
hold up clearly on a new fire from a new region. On Camp, both learned models failed in the
hours when the town of Paradise burned, and distance to the fire did much better then.

- **Camp (held-out test, scored once).** New model 0.828, last round's model 0.817. The
  difference is +0.011, with a 95% interval of −0.011 to +0.035. **The primary hypothesis is
  not supported.** Distance alone scores 0.793.
- **The registered average hides when the models fail.** It gives every hour the same weight,
  and 15 of Camp's 27 scored hours come late on the first day, when only 10–18 destroyed homes
  were still ahead of the fire. There the models beat distance. In the first two hours, when
  13,861 of the 25,318 homes ahead were about to be destroyed, the new model scored 0.50 and
  last round's 0.54, against 0.76 for distance. Weighted by homes lost, the scores are 0.548,
  0.576 and 0.782.
- **Development fires (leave-one-fire-out, not blind).** New model 0.855 (0.831–0.876), last
  round's 0.832 (0.811–0.855). The difference is +0.009 to +0.034, and the new model leads on 9
  of 11 fires. It was chosen on these fires, so this lead is optimistic.
- **Inspected homes are still close to chance.** On Camp: new 0.562, last round's 0.557,
  distance 0.496.
- **The app** keeps last round's model as the default, as registered, and offers the new one
  beside it.

## What changed from revision 4

Chosen after four pilots on the development fires (D046):

- **Training weights.** Inside each fire, destroyed and not-destroyed homes carry the same
  weight, and every fire carries the same total. Revision 4 used random rows, weighted fires
  by the square root of their rows and kept the natural class ratio.
- **Within-hour ranks.** The boosted trees also get each home's percentile among the homes
  still ahead of the fire, for 11 inputs (distance to the known and the recent fire, ember
  exposure, reached share, wind push, downwind distance, gust, fire power nearby, approach
  speed, buildings within 100 m, distance to wildland), monotone where the direction is known.
- **Unchanged.** Inputs, the logistic model, and the final average of logistic and boosted
  trees.

## Amendment 1: following the fire at Camp (D047)

The Camp build audit, which carries no outcome counts, showed only 1,005 of 7,304 GOES-16
detections attributed to the fire, and only 260 of 25,328 homes reached in 36 hours. At Camp
the satellite views the fire at a slant: neighbouring pixels are 3.9 km apart east to west,
more than the 3.5 km link radius set on the Los Angeles fires. A detection now also joins
when its pixel shares an edge with a pixel already in the fire. Camp then gets all 7,304
detections, and 16,525 homes are reached within three hours of the first forecast. Woolsey
gains 10 early scans; every other fire is unchanged. Woolsey and Camp were rebuilt and the
development evaluation rerun before Camp was scored.

## Development: leave-one-fire-out, all homes in the area

Mean ROC-AUC over each fire's eligible hours, from models fitted on the other 10 fires.

| Fire | Homes | Destroyed | Hours | Distance | Earlier (Palisades only) | Last round's model | **New model** |
|---|---|---|---|---|---|---|---|
| Woolsey 2018 | 65,645 | 1,187 | 37 | 0.479 | 0.716 | 0.779 | **0.871** |
| Tick 2019 | 36,930 | 15 | 1 | 0.833 | 0.836 | 0.913 | **0.944** |
| Valley 2020 | 667 | 20 | 1 | 0.800 | 0.414 | 0.760 | **0.778** |
| Bobcat 2020 | 1,065 | 86 | 37 | 0.602 | 0.582 | 0.602 | **0.604** |
| Fairview 2022 | 7,073 | 16 | 1 | 0.561 | 0.815 | 0.964 | **0.957** |
| Borel 2024 | 2,160 | 118 | 36 | 0.791 | 0.639 | 0.831 | **0.879** |
| Bridge 2024 | 1,475 | 41 | 36 | 0.844 | 0.754 | 0.878 | **0.920** |
| Airport 2024 | 5,973 | 118 | 24 | 0.913 | 0.723 | 0.934 | **0.951** |
| Palisades 2025 | 19,506 | 5,024 | 37 | 0.805 | 0.957 | 0.796 | **0.826** |
| Eaton 2025 | 33,994 | 5,832 | 10 | 0.658 | 0.682 | 0.748 | **0.722** |
| Mountain 2024 | 24,907 | 175 | 3 | 0.705 | 0.862 | 0.944 | **0.950** |
| **Mean over fires** | | | | 0.726 | 0.725 | 0.832 | **0.855** |

- **Difference.** New minus last round's: +0.009 to +0.034 (500 fire-stratified block
  resamples). New minus distance: +0.086 to +0.177.
- **Other measures.** Weighted by homes lost: 0.830 against 0.804 (distance 0.686). First 12
  hours: 0.836 against 0.799. Top 10% caught 58.8% of destroyed homes against 51.2%.
- **Inspected homes.** New 0.580, last round's 0.502, distance 0.567. New minus distance:
  −0.028 to +0.072.
- **The big urban fires were already weak.** Weighted by homes lost, Palisades scores 0.661
  (new), 0.606 (last round's) and 0.643 (distance); Eaton 0.643, 0.704 and 0.573. On Woolsey,
  distance is inverted (0.297), because the fire made a long run to Malibu.

## Camp test, scored once

25,318 homes in the area (17,395 inspected), 13,861 destroyed, 27 eligible hours from
07:00 on 8 November to 09:00 on 9 November 2018 (local time). Both models were refitted on all
11 development fires.

| All homes in the area | New model | Last round's model | Distance only | Earlier (Palisades only) |
|---|---|---|---|---|
| Mean over hours (registered) | **0.828** | 0.817 | 0.793 | 0.764 |
| Top 10% caught | 42.5% | 33.9% | 21.9% | 37.8% |
| Weighted by homes lost | 0.548 | 0.576 | **0.782** | 0.671 |
| First 12 hours | 0.767 | 0.744 | **0.873** | 0.735 |
| Caught just before arrival (top 25%) | 18.1% | 20.3% | **42.9%** | 35.3% |

- **Primary.** New minus last round's: +0.011 (−0.011 to +0.035; 1,000 block resamples).
  Not supported.
- **Against distance.** New: +0.035 (−0.089 to +0.146). Last round's: +0.024 (−0.087 to
  +0.132).
- **Inspected homes.** New 0.562, last round's 0.557, distance 0.496, earlier 0.531. New
  minus last round's: −0.052 to +0.069.
- **Probabilities.** The new model's Brier score is 0.184, worse than the base rate's 0.177
  (calibration slope 0.53). The class-balanced model ranks; it does not give usable
  probabilities.

## Exploratory, after the test: the first hours

From `scripts/active_fire/camp_exploratory.py`. Nothing here changes the registered result.

| Local time | Homes ahead | Destroyed | New model | Last round's | Distance |
|---|---|---|---|---|---|
| 11-08 07:00 | 25,318 | 13,861 | 0.501 | 0.538 | 0.758 |
| 11-08 08:00 | 25,314 | 13,861 | 0.505 | 0.532 | 0.738 |
| 11-08 09:00 | 15,647 | 6,810 | 0.619 | 0.661 | 0.868 |
| 11-08 10:00 | 8,803 | 1,371 | 0.717 | 0.681 | 0.904 |
| 11-08 11:00 | 7,013 | 378 | 0.844 | 0.772 | 0.908 |
| 11-08 12:00 | 6,800 | 365 | 0.840 | 0.787 | 0.895 |

Distance led until 6 p.m. on the first day. From 7 p.m. on, with 10–18 destroyed homes left
ahead, both models beat it. At 07:00 the fire-based inputs barely vary, and both models follow
static inputs instead: slope over 100 m (Spearman 0.80), wildland fuel 100–300 m away (0.77)
and buildings within 300 m (−0.67). They put isolated homes in steep brush first, the pattern
of the smaller fires in training. At Camp the dense town burned: buildings within 300 m alone
score 0.72, and gust 0.75.

## Interpretation and limits

- **Weighting.** Equal weight per fire gives a fire with 15 destroyed homes the same say as one
  with 5,000. The selection measure, the mean over fires of the mean over hours, rewards small
  fires and late hours in the same way. Both pull the model towards rural fringe fires rather
  than urban conflagrations.
- **One fire.** An interval that includes zero means the improvement is not demonstrated on
  Camp. It does not show that the two models are equal.
- **Camp's inputs.** GOES-16 pixels at Camp are larger than at any development fire except
  Woolsey. The pipeline works in UTM zone 11 (Camp lies in zone 10). LANDFIRE is the 2016
  edition. 19% of Camp's inspected homes have no footprint within the match distance, against
  0.3–5% on the development fires, so the footprint layer may partly postdate the fire. The
  pooled models do not use footprint area, and the building counts include every inspected
  home. The earlier model does use footprint area, and homes added from footprints may include
  some built after the fire.
- **Pilots for a next round (D050, exploratory).** On the 12 development fires (Camp
  included), none of these beat revision 7 on the destruction-weighted AUC (0.799): weighting
  towards large fires or towards the hours when homes are lost (0.680–0.792), dropping the
  static inputs (0.648), or blending with distance (0.779). A wind-stretched distance from the
  fire-spread ellipse beats plain distance (0.712 against 0.694), and blended 2:1 with the
  model it reaches 0.803, within fit-to-fit jitter. Each change helps some large fires and hurts
  others, so no revision 8 was registered and no test fire was spent. The next gain needs new
  information: more large urban fires in training, or better spread physics.

## Reproduce revision 7

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/v7_pilot.py --population regional  # pilots; variants and runs in D046
PYTHONPATH=src .venv/bin/python scripts/active_fire/fetch_multifire.py --fires camp
PYTHONPATH=src .venv/bin/python scripts/active_fire/build_multifire.py --fires woolsey camp --force
PYTHONPATH=src .venv/bin/python scripts/active_fire/v7_models.py --population regional
PYTHONPATH=src .venv/bin/python scripts/active_fire/v7_models.py --population inspected
PYTHONPATH=src .venv/bin/python scripts/active_fire/camp_test.py   # once; refuses to run again
PYTHONPATH=src .venv/bin/python scripts/active_fire/camp_exploratory.py
PYTHONPATH=src .venv/bin/python scripts/active_fire/v8_pilot.py          # D050, exploratory
PYTHONPATH=src .venv/bin/python scripts/active_fire/v8_wind_distance.py  # D050, exploratory
```

Heavy steps ran under `systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G`.

# Revision 4 — ten development fires, tested once on Mountain (2026-12-10)

Protocol revision 4 was registered in `787eb86` before any revision 4 feature was built. The
model selection (D044) was committed in `e0cc4de` before Mountain was scored. Mountain was
scored once at 2026-12-10 16:23 UTC (`scripts/active_fire/mountain_test.py`; the lock is
`reports/active_fire/mountain_test.json`). Development outputs:
`reports/active_fire/multifire_development_{regional,inspected}.json`.

## Answer in one paragraph

A model trained on many Southern California fires ranks the homes of a fire it has never seen
much better than distance to the fire, and better than the model trained on Palisades alone.
This holds when **every home in the area** is counted, which is the primary population.

- **Mountain (held-out test, scored once).** New model 0.950, distance 0.705. The difference
  is +0.244, with a 95% interval of +0.137 to +0.399. **The primary hypothesis is supported.**
  - Against the Palisades-only model (0.862), the difference is +0.088 (+0.044 to +0.151).
  - The riskiest 10% of the list held 83% of the destroyed homes, against 46% for the
    Palisades-only model and 29% for distance.
- **Development fires (leave-one-fire-out).** Mean 0.827 (0.803–0.852), against 0.729 for
  distance and 0.712 for the Palisades-only model. The new model leads the Palisades-only
  model on 9 of 10 fires. Most of the gain comes from training on many fires: the revision 3
  features pooled over the same fires reach 0.802.
- **Still unsolved: which inspected home in the burn area is lost.** Among inspected homes, no
  model beats distance on new fires. On Mountain the new model scores 0.531 against 0.600 for
  distance; the development mean is 0.501 against 0.564.
- **Palisades is the exception.** The new model never saw Palisades. In Palisades' first 12
  hours, when most homes were lost, its ranking is near chance: 0.63, against 0.94 for the
  model trained on Palisades (exploratory, after the test). Trained on Palisades itself, the
  new features only match the earlier model: 0.963 against 0.957, with the difference's
  interval from −0.007 to +0.035. Adding the other fires to that training does not help
  (0.940).

## Fires

- **Registry.** 20 Southern California and Kern County fires from 2018-11 to 2025-01 with at
  least 20 destroyed DINS structures.
- **Excluded before the heavy downloads (D040).** Seven fires fail the 20 / 20 residential
  rule: Saddleridge, Lake, Bond, Border 32, Highland, Nixon and Franklin.
- **Dropped with no at-risk rows (D043).** Sandalwood and Coastal pass the rule, but every
  building was inside the detected fire area at the first forecast, so there is nothing to
  forecast.
- **What remains.** Ten development fires and the Mountain test fire. All inputs total
  7.91 GB, under the 10 GB rule.

## Development: leave-one-fire-out, all homes in the area

Each fire is scored by models fitted on the other development fires. The value per fire is the
mean ROC-AUC over its eligible issue times: hours with at least 10 destroyed and 10 not
destroyed homes still ahead of the fire.

| Fire | Homes | Destroyed | Hours | Distance | Earlier (Palisades only) | Revision 3 features, all fires | New, logistic | New, boosted | **New, average** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Woolsey 2018 | 65,645 | 1,187 | 37 | 0.480 | 0.713 | 0.850 | 0.795 | 0.736 | 0.779 |
| Tick 2019 | 36,930 | 15 | 1 | 0.833 | 0.836 | 0.906 | 0.885 | 0.936 | 0.937 |
| Valley 2020 | 667 | 20 | 1 | 0.800 | 0.414 | 0.500 | 0.777 | 0.691 | 0.760 |
| Bobcat 2020 | 1,065 | 86 | 37 | 0.602 | 0.582 | 0.720 | 0.611 | 0.619 | 0.618 |
| Fairview 2022 | 7,073 | 16 | 1 | 0.561 | 0.815 | 0.956 | 0.968 | 0.913 | 0.966 |
| Borel 2024 | 2,160 | 118 | 36 | 0.791 | 0.639 | 0.862 | 0.888 | 0.826 | 0.854 |
| Bridge 2024 | 1,475 | 41 | 36 | 0.844 | 0.754 | 0.927 | 0.905 | 0.861 | 0.892 |
| Airport 2024 | 5,973 | 118 | 24 | 0.913 | 0.723 | 0.962 | 0.679 | 0.949 | 0.935 |
| Palisades 2025 | 19,506 | 5,024 | 37 | 0.805 | 0.957* | 0.745 | 0.787 | 0.804 | 0.798 |
| Eaton 2025 | 33,994 | 5,832 | 10 | 0.658 | 0.682 | 0.591 | 0.604 | 0.757 | 0.735 |
| **Mean over fires** | | | | 0.729 | 0.712 | 0.802 | 0.790 | 0.809 | **0.827** |
| 95% interval | | | | 0.664–0.772 | 0.677–0.742 | 0.779–0.826 | 0.761–0.817 | 0.784–0.836 | 0.803–0.852 |
| Top 10% caught (mean) | | | | 40% | 29% | 51% | 49% | 44% | 52% |

\* On Palisades the earlier model is scored out of fold by neighbourhood block, so it learned
from other neighbourhoods of the same fire.

- **Selection.** By the registered rule (highest mean among the new models), the average of
  logistic and boosted (`V4_ensemble`) is the final model (D044).
- **Against distance.** New average minus distance: +0.053 to +0.160 (500 block resamples
  stratified by fire). Boosted: +0.033 to +0.146; logistic: +0.017 to +0.122; revision 3
  features pooled: +0.026 to +0.133; Palisades-only model: −0.063 to +0.044.
- **Against the Palisades-only model.** New average minus Palisades-only: +0.084 to +0.151.
- **Inspected homes (secondary).**
  - Means: distance 0.564 (0.490–0.615), Palisades-only 0.477, revision 3 pooled 0.506,
    logistic 0.499, boosted 0.500, average 0.501 (0.454–0.554).
  - New average minus distance: −0.135 to +0.034.

### Palisades: does adding the other fires help inside Palisades?

The same Palisades homes and hours, scored five ways. Where Palisades data are used for
training, scoring is out of fold by 937.5 m block.

| Method | All homes | Top 10% caught | Inspected homes |
|---|---:|---:|---:|
| Distance to the fire only | 0.805 | 55% | 0.493 |
| Earlier model, trained on Palisades only | 0.957 | 72% | 0.626 |
| New features, trained on Palisades only | 0.963 | 75% | 0.505 |
| New model, trained on the other fires only (never saw Palisades) | 0.798 | 47% | 0.559 |
| New model, trained on Palisades and the other fires | 0.940 | 69% | 0.462 |

Differences from the earlier model (all homes, 500 block resamples):

| Method | Interval of the difference |
|---|---|
| New features, Palisades only | −0.007 to +0.035 |
| Palisades and the other fires | −0.034 to +0.008 |
| Other fires only | −0.253 to −0.107 |

On Palisades, the most accurate ranking is a model that learned from Palisades. More fires did
not make it better there.

## Mountain test, scored once

The final model was refitted on the ten development fires: 774,119 rows in the primary
population. It scored 24,907 Mountain homes, 175 of them destroyed (0.7%), over 3 eligible
issue times: 17:00–19:00 UTC on 2024-11-06, which is 9–11 AM in Los Angeles. After the third
hour, fewer than 10 destroyed homes were still ahead of the detected fire. The test therefore
measures the first three hours, when the fire made its main run.

| Model | All homes: ranking score | Top 10% caught | Inspected homes: ranking score | Top 10% caught |
|---|---:|---:|---:|---:|
| **New model (average, selected)** | **0.950** | **83%** | 0.531 | 10% |
| New, logistic | 0.938 | 77% | 0.489 | 12% |
| New, boosted | 0.957 | 87% | 0.540 | 10% |
| Earlier model, Palisades only | 0.862 | 46% | 0.576 | 13% |
| Distance to the fire only | 0.705 | 29% | 0.600 | 10% |

- **Primary (registered).** New model minus distance, all homes: **+0.244 (95% interval +0.137
  to +0.399, 1,000 block resamples). Supported.**
- **Secondary.**
  - Against the earlier model: +0.088 (+0.044 to +0.151).
  - Earlier model minus distance: +0.058 to +0.297.
  - Inspected homes (1,169 homes, 175 destroyed): new minus distance −0.258 to +0.169; new
    minus earlier −0.208 to +0.103. Not supported.
- **Probabilities are not calibrated across fires.**
  - The ensemble's mean predicted probability is 4.7% against an observed 0.7%. Its Brier
    score is 0.0107, against 0.0066 for always predicting the base rate; calibration slope
    1.28, intercept −1.56.
  - The boosted model alone is close: Brier 0.0062, mean 0.8%. The logistic half pulls the
    average up.
  - Use the output as a ranking, not as a chance of loss.

## Exploratory, after the test: judged just before the fire arrived

The Compare page judges each home on its **last forecast before the detected fire reached
it**. For homes never reached, that is the last hour of the replay. The warning list is the
top 25% of the homes still ahead at that hour. This is not the registered metric: it weights
homes rather than hours, so it follows when homes were actually lost.

The table gives the share of destroyed homes the list caught, with the share of warned homes
that were destroyed in brackets.

| Fire | Homes | Base rate | New model | Earlier model | Distance |
|---|---|---:|---:|---:|---:|
| Palisades | all | 26% | 15% (16%) | **84% (53%)** | 60% (33%) |
| Palisades | inspected | 61% | 13% (57%) | **41% (81%)** | 38% (58%) |
| Eaton | all | 17% | **65% (27%)** | 62% (27%) | 31% (17%) |
| Eaton | inspected | 57% | 31% (66%) | 26% (61%) | 31% (56%) |
| Mountain | all | 0.7% | **100% (2%)** | 83% (2%) | 89% (2%) |
| Mountain | inspected | 15% | 12% (9%) | 30% (20%) | **50% (18%)** |

- **Palisades, hour by hour (all homes).** In Palisades' first 12 hours the new model's mean
  ranking score is 0.63. The earlier model scores 0.94 and distance 0.62. The new model
  trained on Palisades and the other fires scores 0.88.
  - In the very first hour, the homes the fire reached next sat at the new model's 41st
    percentile on average, against the 78th for distance.
  - The registered metric gives every eligible hour the same weight. Later hours, when only
    19–41 of the homes still ahead were destroyed, lift the new model's Palisades average to
    0.80.
  - Mountain's three eligible hours are all early, so the test result reflects the early
    phase.
- **A likely reason.** Under the registered weighting, each fire's weight grows with √(at-risk
  rows). Woolsey and Tick therefore carry the most weight, and in both, scattered homes at the
  wildland edge were lost: Tick has 1.16 million rows but 15 destroyed homes. Palisades and
  Eaton were dense-neighbourhood fires. Weighting fires by destroyed homes is a candidate for
  a next registered revision. It cannot be tested blind on Mountain again.

## Interpretation and limits

1. **On a new fire, across a whole area, the multi-fire model is the best ranking tested.**
   This is the practical question: which part of the area to warn first.
2. **Inside the burn area, which inspected home is lost is still not predictable** from
   public, time-stamped fire and wind data. This holds on Mountain, on Eaton (revision 3) and
   on the development fires.
3. **The Mountain interval is wide** (+0.137 to +0.399). The result rests on 175 destroyed
   homes and three hours. Eaton is not blind in revision 4, because its revision 3 test is
   complete. Tick, Valley and Fairview add one eligible hour each.
4. **For Palisades, the earlier model is the better description.** The web app opens
   Palisades on it, with the new model and distance one click away (D045).
5. **Labels and rights are unchanged.** Labels are DINS inspection categories. Predictions,
   maps and app screenshots stay local.

## Reproduce revision 4

Each heavy step runs under the memory cap. Mountain's test refuses to run again once its
report exists.

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/fetch_multifire.py
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/build_multifire.py
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/multifire_models.py --population regional
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/multifire_models.py --population inspected --selected V4_ensemble
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/mountain_test.py --selected V4_ensemble
```

# Revision 3 — Palisades development, Eaton test (2026-11-30)

Protocol: revision 3 plus amendment 1, committed before any Phase 4 model was fitted
(`29738d6`) and before any Eaton score (`d5ac273`). Palisades is development; Eaton was scored
once (`scripts/active_fire/eaton_test.py`, lock file in `reports/active_fire/`).

## Answer in one paragraph

With public, account-free, time-stamped data (GOES-18 and VIIRS fire detections and HRRR
wind forecasts), **knowing where the fire is helps say which part of a region will burn, but
not which inspected house in the burn area will be lost.**

- **Primary question (inspected buildings only).** On the held-out Eaton fire, adding fire
  and wind information to pre-fire building features did not improve the ranking of eventual
  destruction among buildings not yet reached. Every model was close to chance: mean AUC
  0.50–0.58. The difference was +0.011, with a 95% interval of −0.033 to +0.033. **The
  primary hypothesis is not supported.**
- **Secondary question (every residential building in the region).** Fire information
  ranked buildings far better than pre-fire features. The boosted static + dynamic model
  reached 0.72, distance to the detected fire 0.66, and static-only models 0.27–0.33. A
  static model trained on Palisades learns Palisades' geography, and that geography is
  reversed on Eaton.

## Data (all account-free; inputs carry their availability time)

| Input | Use | Volume | Terms |
|---|---|---|---|
| GOES-18 ABI L2 FDC CONUS (`noaa-goes18`), 2025-01-07 18:00 → 01-09 18:00 UTC | Fire pixels every 5 min; footprints ~2.3 × 2.7 km. Median creation latency 1.6 min | 576 files, 131 MB | NOAA open data |
| VIIRS I-band enterprise active fires, S-NPP / NOAA-20 / NOAA-21 (`noaa-nesdis-*-pds`) | 375 m fire pixels; 30 granules over LA found by 2,463 header range reads. Median latency 43 min | 39 MB | NOAA open data |
| HRRR 10 m wind and surface gust (`noaa-hrrr-bdp-pds`), 45 hourly runs × leads 3/5/7 h | Forecast wind; the run used at *t* is initialised ≤ *t* − 2 h; grid-relative winds rotated to earth-relative | 820 MB transferred, cropped to 3 MB | NOAA open data |
| ORNL/FEMA USA Structures, DINS extent + 600 m | Building density, nearest building, regional population | 23,333 / 50,053 footprints | CC BY 4.0 |
| USGS 3DEP 1/3″ (windowed COG reads), 10 m | Elevation, slope, TPI, aspect | — | Public domain |
| LANDFIRE LF2024 FBFM40, 30 m | Wildland fuel distance and ring shares | 1.3 MB | Public |
| WFIGS final perimeters and discovery times | Ignition times, Eaton origin. Perimeters are context only, never a feature | — | Public |
| Farajpoor & Narimani feature table (GitHub `c7515c0f53`, SHA-256 `a2fbc703…`) | Stage 1 replication only | 5.0 MB | MIT code; contains OSM-derived (ODbL) and DINS-derived columns |

Total new download ≈ 1.0 GB, within the 10 GB limit. Detections are assigned to each fire by
causal clustering. A detection belongs to the fire if it lies within 6 km of the seed or
within 3.5 km of a detection of that fire available no later than itself. The seed is the
Eaton origin from WFIGS; WFIGS gives no Palisades origin, so the seed there is the Pacific
Palisades locality. Attributed detections: Palisades 5,482 GOES + 2,907 VIIRS; Eaton
2,609 + 1,533.

## Stage 1 — static baseline on Palisades (gate passed)

All 9,864 residential records matched the published table within 5 m (Farajpoor: 9,883),
with 100% label agreement. Evaluation is five-fold GroupKFold over 937.5 m blocks, reported
as mean ± SD of the per-fold AUC.

| Model | Fold AUC | Published |
|---|---|---|
| Farajpoor M3 predictors, logistic | 0.754 ± 0.070 | 0.756 ± 0.092 |
| Farajpoor M3 predictors, boosted (our HGB; theirs XGBoost) | 0.795 ± 0.068 | 0.753 ± 0.060 |
| Farajpoor M3 without assessor fields, logistic | 0.752 ± 0.070 | — |
| Portable static set (ours; computable for any fire), logistic | 0.724 ± 0.087 | — |
| Portable static set, boosted | 0.746 ± 0.085 | — |

The replication is within the published spread. The assessor fields add nothing (0.754 vs
0.752), so the portable set leaves them out. It is weaker than the published set mainly
because it lacks the Sentinel-2 vegetation indices and road metrics.

## Stage 2 — timing audit (gate passed)

At each hourly issue time, a building is "reached" if it lies inside a known GOES fire-pixel
footprint or within one pixel radius of a known VIIRS detection. Thirty minutes after
ignition (19:00 UTC), 8,300 of 9,864 Palisades residences were still outside the known fire
area, and 5,024 of those were later destroyed. Seventeen Palisades issue times met the rule
of at least 50 later-destroyed at-risk buildings (needed: 2). Eaton had 10,256 of 12,180
residences at risk at 03:00 UTC, and every residence was reached by 14:00 UTC. The GOES
footprints are coarse, so "reached" is conservative: some buildings are removed from scoring
before flames arrive.

## Stage 3 — Palisades development (out-of-fold, 17 eligible issue times)

Mean over issue times; 95% intervals from 1,000 block resamples.

| Model | Inspected: AUC | Inspected: Recall@10% | Regional: AUC | Regional: Recall@10% |
|---|---|---|---|---|
| Static, logistic (S) | 0.577 [0.51, 0.65] | 0.103 | 0.815 [0.76, 0.86] | 0.369 |
| Dynamic only, logistic (D) | 0.587 | 0.100 | 0.851 | 0.371 |
| Static + dynamic, logistic (SD) | 0.583 [0.52, 0.66] | 0.108 | 0.871 [0.83, 0.91] | 0.384 |
| Static, boosted | 0.629 | 0.127 | 0.912 | 0.457 |
| Static + dynamic, boosted | 0.628 | 0.112 | 0.938 | 0.476 |
| Distance to known fire (unfitted) | 0.466 | 0.082 | 0.622 | 0.137 |
| **SD − S, logistic** | +0.006 [−0.010, +0.022] | | **+0.056 [+0.016, +0.096]** | |
| SD − S, boosted | −0.001 [−0.021, +0.021] | | +0.026 [+0.012, +0.053] | |

Rows: 41,536 inspected-building rows (8,300 buildings) and 205,720 regional rows
(19,524 buildings). Recall@10% is capped by prevalence: with 26% of at-risk buildings later
destroyed, at most 0.38 of them fit in the top 10%.

## Eaton test — scored once (10 eligible issue times, 03:00–12:00 UTC on 2025-01-08)

| Model | Inspected: AUC | Inspected: Recall@10% | Regional: AUC | Regional: Recall@10% |
|---|---|---|---|---|
| Static, logistic (S) | 0.503 [0.44, 0.58] | 0.097 | 0.267 [0.21, 0.33] | 0.009 |
| Dynamic only, logistic (D) | 0.533 [0.43, 0.61] | 0.092 | 0.525 [0.37, 0.61] | 0.118 |
| Static + dynamic, logistic (SD) | 0.514 [0.44, 0.59] | 0.085 | 0.536 [0.39, 0.61] | 0.119 |
| Static, boosted | 0.578 [0.51, 0.63] | 0.126 | 0.333 [0.25, 0.42] | 0.037 |
| Static + dynamic, boosted | 0.575 [0.52, 0.62] | 0.117 | **0.718 [0.64, 0.81]** | **0.211** |
| Distance to known fire (unfitted) | 0.565 [0.50, 0.64] | 0.094 | 0.657 [0.58, 0.75] | 0.166 |
| **Primary: SD − S, logistic, inspected** | **+0.011 [−0.033, +0.033] → not supported** | | | |
| SD − S, logistic, regional (secondary) | | | +0.269 [+0.121, +0.346] | |
| SD − S, boosted | −0.003 [−0.029, +0.030] | | +0.385 [+0.274, +0.516] | |

Test rows: 55,264 inspected (10,256 buildings) and 421,042 regional (34,009 buildings).

Exploratory, not pre-registered (`eaton_exploratory_vs_distance.json`): boosted SD minus the
distance ranking is +0.06 [−0.03, +0.15] regional and +0.01 [−0.10, +0.08] inspected. On
Eaton the best model is therefore not reliably better than distance to the detected fire.

**By hours until the building was first inside the detected area.** Regional boosted SD
scores 0.74 at 0–3 h and 0.70 at 3–12 h. On inspected buildings, every model is at or below
0.62 at every lead time.

**Calibration.** Probabilities trained on Palisades do not transfer to Eaton: the mean
calibration slope is 0.2–0.4 for inspected buildings, and the static models' slope is
negative regionally. Use rankings, not probabilities.

## Why the static models reverse

These diagnostics were computed after the test; they do not change it. Pooled univariate AUCs
on the regional population, Palisades vs Eaton:

| Feature | Palisades | Eaton |
|---|---|---|
| Elevation | 0.32 | 0.97 |
| Distance to wildland fuel | 0.55 | 0.29 |
| Downwind cosine | 0.80 | 0.45 |
| Building gust | 0.63 | 0.81 |

In the Palisades region, destroyed homes are lower than the unburned ones. In the Eaton
region, they are higher, in the Altadena foothills above flat, unburned Pasadena. A static
model fitted on one fire learns where that fire burned. Downwind alignment was strongly
informative in Palisades but not in Eaton, where much of the unburned area also lay
downwind of the origin.

## Interpretation and limits

1. **Inspected buildings are the hard question.** Inside the area that burns, survival
   depends on things these inputs do not observe: construction, defensible space,
   firefighting, and ember exposure at the scale of a single house. The same conclusion
   came from Syphard & Keeley (2019) and Zamanialaei (2025).
2. **The regional result depends on an assumption.** It treats every uninspected footprint
   as not destroyed. It mostly measures which neighbourhoods the fire reached, and plain
   distance to the detected fire does nearly as well on Eaton.
3. **The data are coarse.** GOES pixels are 2–3 km wide, VIIRS passes are a few times a
   day, and no perimeter, aerial infrared or field report was used. Operational agencies
   would have more.
4. **Evidence is thin.** There are two fires, with one test fire and ten eligible test hours.
   Development used one fire, and the static features are not portable between fires.
5. **Labels and rights are unchanged.** Labels are DINS inspection categories with the
   noise measured in Phase 3. DINS reuse terms remain unconfirmed, so predictions, maps and
   app screenshots stay local.

## Reproduce

Every stage in one command (each heavy step under the memory cap; `--serve` opens the app at
the end; drop `--skip-fetch` on a machine without the inputs):

```bash
.venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
```

The same steps one by one:

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/fetch_inputs.py goes viirs hrrr footprints perimeter terrain landfire
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/build_dataset.py
```

```bash
PYTHONPATH=src systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G .venv/bin/python scripts/active_fire/build_dataset.py --population regional
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage1_static.py
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage3_dynamic.py --population dins
```

```bash
PYTHONPATH=src .venv/bin/python scripts/active_fire/stage3_dynamic.py --population regional
```

`scripts/active_fire/eaton_test.py` refuses to run again once its report exists. To view the
local-only forecast replay:

```bash
EMBER_FORECAST=1 PYTHONPATH=src .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```
