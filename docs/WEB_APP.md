# EmberEstimate web app

A local web app for the Phase 4 active-fire forecasts. It replaces the sidebar-driven
Streamlit forecast page with three top-level pages:

| Page | What it shows |
|---|---|
| **Replay** | Full-screen map. Each forecast hour shows the fire area known from GOES-18 and VIIRS, the homes already reached, and the warning list (the top 10% of homes still ahead of the fire). *Show what happened* recolours homes by the DINS outcome and compares the list with what happened. A timeline at the bottom plays the fire hour by hour. |
| **Results** | Ranking score (AUC) and top-10% recall for the warning model, buildings-only and distance-only rankings, per-hour chart (with a table view), the Eaton test card and the replication check. |
| **About** | What the app is, how to read it, data sources and the local-only notice. |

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
`eaton_test.json`; it is never scored by the app.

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
* `GET /api/results`: summaries of `stage3_palisades[_regional].json`, `eaton_test.json` and
  `stage1_static.json`.

## Data rules

The app reads the git-ignored outputs in `data/active_fire` and `reports/active_fire` and
never writes them. It answers loopback clients only (bind address plus middleware). It shows
no addresses or owner names. Keep maps and screenshots private while the DINS reuse terms are
unconfirmed. Only the background street map is fetched from the internet: OpenFreeMap's
Positron style (free, no account or key; OpenStreetMap data). Offline, the map falls back to a
plain background and the fire and homes still draw.
