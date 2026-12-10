# EmberEstimate web app

A local web app for the Phase 4 active-fire forecasts. It replaces the sidebar-driven
Streamlit forecast page with four top-level pages:

| Page | What it shows |
|---|---|
| **Replay** | Full-screen map. Each forecast hour shows the fire area known from GOES and VIIRS, the homes already reached, and the warning list (the top 10% of homes still ahead of the fire). *Show what happened* recolours homes by the DINS outcome and compares the list with what happened. A timeline at the bottom plays the fire hour by hour. |
| **Compare** | Two linked maps side by side. Left, **"What the inspectors found"**: every home coloured by the CAL FIRE damage inspection (destroyed, damaged, no damage; homes not inspected in grey when *All in the area* is chosen). Right, **"What our new model predicted"** (or the earlier model, or distance alone, as chosen under *Ranking*): by default each home's **last forecast before the fire reached it** (a warning only helps before the fire arrives; homes never reached use the last hour of the replay), or, with *At a chosen hour*, every home's forecast at the hour on the timeline, with the fire area detected so far. *Risk* shades each home by its rank among the homes still ahead of the fire (top 10%, top 25%, top 50%, 25–50%, bottom 25%; grey when the fire was already there); *Right or wrong* marks each home as a correct warning, false alarm, miss or correctly calm home for the chosen warning list (top 10/25/50%). Panning or zooming one map moves the other; clicking a home opens its inspection result on the left and the forecast (its hour, risk rank and whether it was right) on the right. A scorecard counts the four outcomes and states precision against the base rate, the share of destroyed homes caught and the random baseline. |
| **Results** | Revision 7 first: the new model against last round's model and distance over 11 fires (average ranking score, first 12 hours, hours weighted by homes lost, the arrival scorecard), the interval for the difference, a fire-by-fire table and the Camp test card (locked until its one test has run). Then revision 4 (labelled last round's model once revision 7 results exist): average ranking score over fires the model never saw, with 95% intervals; a fire-by-fire table; the Palisades experiment; the Mountain test card. The revision 3 Palisades/Eaton results follow as "The first study". |
| **About** | What the app is, how to read it, data sources and the local-only notice. |

A fire picker (grouped *January 2025*, *Held-out test fire*, *Earlier fires*) sits in the top
bar on the Replay and Compare pages. When the revision 4 outputs exist
(`data/active_fire/multi/<fire>/scores_<population>.parquet`, written by
`scripts/active_fire/multifire_models.py`), the fires with forecasts are listed (plus Mountain,
locked until its one test has run) and three rankings are offered on the Replay and Compare
pages:

* **New model**: the model selected on the development fires, scored on each fire by a model
  fitted on the other fires (leave-one-fire-out), so it never saw the fire it is shown on;
* **Earlier model**: the revision 3 model trained on Palisades alone (out of fold by
  neighbourhood block on Palisades itself);
* **Distance only**: homes closest to the detected fire first.

A fire opens on the model that learned from that fire when there is one, otherwise on the new
model: Palisades opens on the earlier model, with a note saying why, and every other fire on
the new model (D045). Without the revision 4 outputs the app falls back to the revision 3 files.

Revision 7 adds a second pooled model. When `data/active_fire/multi/<fire>/scores_v7_<population>.parquet`
exists (written by `scripts/active_fire/v7_models.py` for the development fires and by
`camp_test.py` for Camp), the app reads it instead of the revision 4 file and offers four
rankings: the default pooled model, the other pooled model (`alternative`), the earlier model
and distance. Which pooled model is the default was fixed before the test (protocol
revision 7): the revision 7 model (`V7_ensemble`, "New model") only if `camp_test.json` reports
the primary hypothesis supported; otherwise last round's model (`V4_ensemble`) stays the
default and the revision 7 model is one click away, with a note saying why. Camp is listed,
locked, until its one test has run.

## Run it

```bash
cd ~/EmberEstimate
uv pip install --python .venv/bin/python fastapi uvicorn
cd web && npm install && npm run build && cd ..
.venv/bin/python scripts/run_app.py
```

`run_app.py` builds the front end if `web/dist` is missing, picks the next free port from 8600,
opens the browser and binds 127.0.0.1 only. Options: `--demo` (made-up data written to
`outputs/demo_app`), `--build` (rebuild the front end), `--port`, `--no-browser`.

Eaton appears only after `eaton_test.py` has produced `test[_regional]_eaton.parquet` and
`eaton_test.json` (revision 3); Mountain, the revision 4 test fire, appears only after
`mountain_test.py` has written `data/active_fire/multi/mountain/scores_*.parquet`; Camp, the
revision 7 test fire, only after `camp_test.py` has written its `scores_v7_*.parquet` and
`camp_test.json`. The app never scores a fire itself.

## Develop

```bash
.venv/bin/python scripts/run_app.py --demo --no-browser   # API on :8600
cd web && npm run dev                                      # UI on :5173, proxies /api
```

## How it works

* `GET /api/meta`: which fires and populations are built on this computer.
* `GET /api/replay/{fire}?population=dins|regional`: one bundle per replay. Building positions
  and outcomes as arrays; `reached_at` (first hour each home was inside the detected fire
  area) and one hours x homes uint8 matrix of risk percentiles per ranking, all base64. About
  1 MB per ranking for the regional Palisades population; the browser plays every hour without
  another request and updates only the homes whose state changed (MapLibre feature state).
  Revision 4 bundles add `damage` (0 no damage .. 4 destroyed, 9 not inspected), which the
  Compare page colours by; its right map recomputes the warning list, agreement and scorecard
  in the browser (`web/src/lib/compare.ts`). When the scores carry the earlier model's column
  they also add an `earlier` ranking matrix, `ranking_labels`, `default_ranking` and a
  `ranking_note` (Palisades). Revision 7 bundles carry an `alternative` matrix (the pooled
  model that is not the default), `ranking_short` (short names such as "New model" and "Last
  round's model") and a `ranking_note` explaining which pooled model leads and why.
* `GET /api/results`: summaries of `stage3_palisades[_regional].json`, `eaton_test.json`,
  `stage1_static.json`, under `multifire` the revision 4 reports
  `multifire_development_{regional,inspected}.json` and `mountain_test.json`, and under
  `revision7` `v7_development_{regional,inspected}.json` and `camp_test.json` (with
  `supported`, which sets the default pooled model).

## Data rules

The app reads the git-ignored outputs in `data/active_fire` and `reports/active_fire` and
never writes them. It answers loopback clients only (bind address plus middleware). It shows
no addresses or owner names. Keep maps and screenshots private while the DINS reuse terms are
unconfirmed. Only the background street map is fetched from the internet: OpenFreeMap's
Positron style (free, no account or key; OpenStreetMap data). Offline, the map falls back to a
plain background and the fire and homes still draw.
