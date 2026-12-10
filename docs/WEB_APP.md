# EmberEstimate web app

A local web app (FastAPI + React) for the Phase 4 active-fire forecasts. Four top-level pages,
no sidebar:

| Page | What it shows |
|---|---|
| **Replay** | Full-screen map of one fire, hour by hour. The fire area known from GOES-18 and VIIRS at that hour; homes still ahead coloured by risk (warning list = top 10%, watch = next 20%); homes the fire has reached showing their real outcome only once it arrives (*Live forecast*), or every outcome from the start (*Final damage*). Side card tabs: **Layers** (colour mode, which ranking makes the warning list, map or aerial background, inspected vs all homes, legend), **Warn now** (the five densest warning zones, click to fly there) and **Track record** (share of lost homes that were on each method's list before the fire arrived, median lead time, false alarms). Click a home for its risk percentile, outcome (once known) and before/after aerial photos. |
| **Results** | An *at a glance* chart (one row per fire: new model minus previous model with its 95% interval, marked clearly better, clearly worse or not clear), the registered revision-4 test (new model vs previous model, with its 95% interval), cards and an hour-by-hour chart for the new model, the previous model, buildings-only and distance-only, where the gain comes from (ablation), the tuning table, the Eaton results (revision-3 test where its report exists, plus the exploratory revision-4 second look) and the reverse transfer. Once the Park Fire has been scored: the Park test (the clean third fire, revision 5) with its footprint-free robustness check, or a *not evaluable* card if too few forecast hours qualify. |
| **Data** | The tables for presenting the data: fires and populations, the spatial train/test split (map of 937.5 m blocks per round, fold table, Eaton row), DINS damage labels, the 36 model inputs (12 tagged *New*) with medians by outcome and single-feature AUC, forecast hours (which were scored, AUC per hour), example training rows, a before/after photo gallery and the sources table. |
| **About** | How to read the replay, the three warning methods, data sources and the local-only notice. |

## Run it

```bash
cd ~/EmberEstimate
uv pip install --python .venv/bin/python fastapi uvicorn pillow
cd web && npm install && npm run build && cd ..
.venv/bin/python scripts/run_app.py
```

`run_app.py` builds the front end if `web/dist` is missing, picks the next free port from 8600,
opens the browser and binds 127.0.0.1 only. Options: `--demo` (made-up data written to
`outputs/demo_app`), `--build` (rebuild the front end), `--port`, `--no-browser`.

What appears depends on which outputs exist in `data/active_fire` and `reports/active_fire`:

| Output | Written by | Enables |
|---|---|---|
| `oof[_regional]_palisades.parquet`, `stage3_palisades[_regional].json` | `stage3_dynamic.py` | Palisades replay (previous model, distance), Results, Data page |
| `oof_r4[_regional]_palisades.parquet`, `r4_<population>.json` | `stage_r4.py` | *New model* ranking (default), revision-4 results, the 12 new features |
| `test_r4[_regional]_eaton.parquet` | `stage_r4.py` (exploratory second look) | Eaton replay with all three rankings |
| `test[_regional]_eaton.parquet`, `eaton_test.json` | `eaton_test.py` (single scoring) | Eaton revision-3 test card; preferred as the Eaton baseline file when present |
| `test_r5[_regional]_park.parquet`, `park_test.json` | `park_test.py score` (single scoring) | The Park Fire everywhere in the app (replay in Pacific summer time, results section, data tables). Park stays hidden until `park_test.json` exists, so nothing about its outcomes is shown before the registered score. No before/after photos for Park. |

The app never scores anything itself.

## Develop

```bash
.venv/bin/python scripts/run_app.py --demo --no-browser   # API on :8600
cd web && npm run dev                                      # UI on :5173, proxies /api
```

Tests: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_webapp.py` (made-up demo data,
network calls mocked) and `cd web && npx tsc --noEmit && npm run build`.

## How it works

* `GET /api/meta`: which fires and populations are built on this computer, whether photos
  can be fetched, ranking labels.
* `GET /api/replay/{fire}?population=dins|regional`: one bundle per replay. Building positions
  and outcomes as arrays; `reached_at` (first hour each home was inside the detected fire
  area) and one hours x homes uint8 matrix of risk percentiles per ranking (`model` = the
  newest model, `previous` = the revision-3 model when a newer one exists, `distance`), all
  base64, plus `ranking_labels` and `ranking_models`. About 1 MB per ranking for the regional
  Palisades population; the browser plays every hour without another request and updates
  only the homes whose state changed (MapLibre feature state).
* `GET /api/results`: summaries of `stage3_palisades[_regional].json`, `r4_<population>.json`,
  `eaton_test.json` and `stage1_static.json`.
* `GET /api/data`: the Data page tables. The fold assignment is recomputed with the same
  `GroupKFold(5)` over blocks that produced the out-of-fold scores, so the map shows the real
  split. Cached until an input file changes.
* `GET /api/photo/{fire}/{population}/{index}/{before|after}`: a 320 px JPEG of a 70 m box
  around one home. *Before*: USDA NAIP, pinned to the 2024 flights through the ImageServer's
  `exportImage`. *After*: NOAA NGS emergency-response imagery of 28 January 2025 (about
  7.5 cm), windowed reads of the tiled GeoTIFFs on AWS Open Data. Cached in
  `data/active_fire/photos`; a 404 shows a placeholder. The *after* photo stays hidden in the
  live replay until the fire reaches the home.

Colours (`web/src/colors.ts`) were checked with the dataviz palette validator: home states
and the four model colours separate under colour-blind simulation and normal vision.

## Data rules

The app reads the git-ignored outputs in `data/active_fire` and `reports/active_fire` and
never writes them, apart from the photo cache. It answers loopback clients only (bind address
plus middleware). It shows no addresses or owner names. Keep maps, photos and screenshots
private while the DINS reuse terms are unconfirmed. From the internet it fetches only
background maps (OpenFreeMap Positron, USGS imagery tiles; no account or key) and, when a home
is opened, its aerial photos from the public USDA and NOAA servers (the request names a small
map box, nothing else). Offline, the map falls back to a plain background and the fire and
homes still draw.
