# Phase 4 — active-fire building-risk forecasting: results

Date: 2026-11-30. Branch `codex/active-fire-forecasting-app`. Protocol: revision 3 plus
amendment 1 (docs/PREREGISTERED_EVALUATION_PROTOCOL.md), committed before any Phase 4 model
was fitted (`29738d6`) and before any Eaton score (`d5ac273`). Palisades is development; Eaton
was scored once (`scripts/active_fire/eaton_test.py`, lock file in `reports/active_fire/`).
Raw outputs are local: `reports/active_fire/*.json` (git-ignored by the repository rule) and
`data/active_fire/` (data, predictions, models).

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
