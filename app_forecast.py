"""Opt-in "forecast replay" page (EMBER_FORECAST=1, loopback only).

Replays the Phase 4 research forecasts hour by hour: the fire area known from satellite
detections at the issue time, buildings already reached, and the ranked risk of the buildings
not yet reached. Palisades scores are out-of-fold (development); Eaton scores come from the
single protocol-revision-3 test. DINS outcomes are shown only on request. Everything is read
from local, git-ignored files; DINS derivative rights are unresolved, so nothing may be shared.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/active_fire"
FORECAST_PAGES = ["Forecast replay · active fire"]
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
SCORES = {"Static + dynamic, boosted (SD_hgb)": "SD_hgb",
          "Static + dynamic, logistic (SD_logistic)": "SD_logistic",
          "Static only, logistic (S_logistic)": "S_logistic",
          "Distance to known fire (unfitted)": "distance_rank"}
FILES = {("Palisades", "DINS"): "oof_palisades",
         ("Palisades", "Regional"): "oof_regional_palisades",
         ("Eaton", "DINS"): "test_eaton", ("Eaton", "Regional"): "test_regional_eaton"}


def allowed() -> bool:
    if (st.get_option("server.address") or "") not in LOOPBACK:
        st.error("Forecast replay only runs on a loopback address. Restart with "
                 "`--server.address 127.0.0.1`. Nothing is shown.")
        return False
    st.error("LOCAL-ONLY research replay with DINS-derived outcomes. Not an evacuation, "
             "suppression or insurance tool. Do not share or deploy.")
    return True


def to_lonlat(x, y):
    from rasterio.warp import transform

    lon, lat = transform("EPSG:32611", "EPSG:4326", list(map(float, x)), list(map(float, y)))
    return np.array(lon), np.array(lat)


@st.cache_data
def load(fire: str, population: str):
    suffix = "" if population == "DINS" else "_regional"
    scores_path = DATA / f"{FILES[(fire, population)]}.parquet"
    if not scores_path.exists():
        return None
    scores = pd.read_parquet(scores_path)
    rows = pd.read_parquet(DATA / f"forecast_rows{suffix}_{fire.lower()}.parquet",
                           columns=["record_id", "issue", "reached"])
    buildings = pd.read_parquet(DATA / f"buildings{suffix}_{fire.lower()}.parquet",
                                columns=["record_id", "x", "y", "destroyed"])
    buildings["longitude"], buildings["latitude"] = to_lonlat(buildings["x"], buildings["y"])
    detections = pd.read_pickle(DATA / f"detections_{fire.lower()}.pkl")
    return scores, rows, buildings, detections


def fire_layers(known: pd.DataFrame):
    import pydeck as pdk

    goes = known[known["source"] == "goes18"]
    polygons = []
    for footprint in {tuple(map(tuple, f)) for f in goes["footprint"]}:
        lon, lat = to_lonlat([p[0] for p in footprint], [p[1] for p in footprint])
        polygons.append({"polygon": [[float(a), float(b)] for a, b in zip(lon, lat, strict=True)]})
    viirs = known[known["source"] != "goes18"].copy()
    viirs["longitude"], viirs["latitude"] = to_lonlat(viirs["x"], viirs["y"])
    return [pdk.Layer("PolygonLayer", polygons, get_polygon="polygon",
                      get_fill_color=[255, 140, 0, 40], get_line_color=[255, 140, 0, 160],
                      line_width_min_pixels=1),
            pdk.Layer("ScatterplotLayer", viirs[["longitude", "latitude"]],
                      get_position="[longitude, latitude]", get_fill_color=[220, 20, 20, 200],
                      get_radius=120)]


def static_map(known, reached, at_risk, show_outcome):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    figure, axis = plt.subplots(figsize=(9, 6), dpi=110)
    for footprint in {tuple(map(tuple, f)) for f in known.loc[known["source"] == "goes18",
                                                              "footprint"]}:
        lon, lat = to_lonlat([p[0] for p in footprint], [p[1] for p in footprint])
        axis.add_patch(Polygon(np.c_[lon, lat], closed=True, facecolor=(1, 0.55, 0, 0.15),
                               edgecolor=(1, 0.55, 0, 0.6), linewidth=0.5))
    axis.scatter(reached["longitude"], reached["latitude"], s=1, c="0.6", label="reached")
    if show_outcome:
        colour = np.where(at_risk["destroyed"] == 1, "black", "tab:green")
        axis.scatter(at_risk["longitude"], at_risk["latitude"], s=2, c=colour)
    else:
        axis.scatter(at_risk["longitude"], at_risk["latitude"], s=2,
                     c=at_risk["risk_percentile"], cmap="plasma", vmin=0, vmax=100)
        top = at_risk[at_risk["top10"]]
        axis.scatter(top["longitude"], top["latitude"], s=6, facecolors="none",
                     edgecolors="red", linewidths=0.4, label="top 10%")
    viirs = known[known["source"] != "goes18"]
    if len(viirs):
        lon, lat = to_lonlat(viirs["x"], viirs["y"])
        axis.scatter(lon, lat, s=4, c="red", marker="x", linewidths=0.5, label="VIIRS")
    axis.set_aspect(1 / np.cos(np.radians(34.1)))
    axis.legend(loc="lower left", fontsize=7, markerscale=3)
    axis.set_xlabel("longitude")
    axis.set_ylabel("latitude")
    figure.tight_layout()
    return figure


def render_forecast(page: str):
    import pydeck as pdk

    from emberestimate.active_fire.modeling import metrics

    if not allowed():
        return
    left, middle, right = st.columns(3)
    fire = left.selectbox("Fire", ["Palisades", "Eaton"])
    population = middle.selectbox("Population", ["DINS", "Regional"],
                                  help="DINS: inspected residential buildings (primary). "
                                       "Regional: plus uninspected residential footprints, "
                                       "assumed not destroyed (secondary).")
    score_label = right.selectbox("Score", list(SCORES))
    loaded = load(fire, population)
    if loaded is None:
        st.info("No forecasts yet: run scripts/active_fire/stage3_dynamic.py and eaton_test.py.")
        return
    scores, rows, buildings, detections = loaded
    issues = sorted(scores["issue"].unique())
    issue = st.select_slider("Issue time (UTC)", options=issues,
                             format_func=lambda t: pd.Timestamp(t).strftime("%b %d %H:%M"))
    column = SCORES[score_label]
    at_risk = scores[scores["issue"] == issue].merge(
        buildings[["record_id", "longitude", "latitude"]], on="record_id")
    reached_ids = rows.loc[(rows["issue"] == issue) & rows["reached"], "record_id"]
    reached = buildings[buildings["record_id"].isin(reached_ids)]
    known = detections[detections["available"] <= issue]
    rank = at_risk[column].rank(pct=True)
    at_risk["top10"] = rank >= 0.9
    show_outcome = st.toggle("Show eventual DINS outcome (hindsight)", value=False)
    colours = []
    for p, top, destroyed in zip(rank, at_risk["top10"], at_risk["destroyed"], strict=True):
        if show_outcome:
            colours.append([0, 0, 0, 230] if destroyed else [40, 160, 80, 160])
        else:
            colours.append([int(255 * p), int(60 * (1 - p)), int(220 * (1 - p)),
                            230 if top else 120])
    at_risk["colour"] = colours
    at_risk["risk_percentile"] = (100 * rank).round(0)
    a, b, c, d = st.columns(4)
    a.metric("Detections known", f"{len(known):,}")
    b.metric("Buildings reached", f"{len(reached):,}")
    c.metric("Buildings at risk (scored)", f"{len(at_risk):,}")
    if at_risk["destroyed"].nunique() == 2:
        m = metrics(at_risk["destroyed"], at_risk[column], probability=False)
        d.metric("AUC / Recall@10% (hindsight)", f"{m['roc_auc']:.2f} / {m['recall_at_10pct']:.2f}")
    view = pdk.ViewState(latitude=float(buildings["latitude"].mean()),
                         longitude=float(buildings["longitude"].mean()), zoom=12)
    layers = fire_layers(known) + [
        pdk.Layer("ScatterplotLayer", reached[["longitude", "latitude"]],
                  get_position="[longitude, latitude]", get_fill_color=[120, 120, 120, 90],
                  get_radius=8),
        pdk.Layer("ScatterplotLayer",
                  at_risk[["record_id", "longitude", "latitude", "colour", "risk_percentile"]],
                  get_position="[longitude, latitude]", get_fill_color="colour", get_radius=10,
                  pickable=True)]
    if st.toggle("Static map (no WebGL needed)", value=True):
        st.pyplot(static_map(known, reached, at_risk, show_outcome))
    else:
        st.pydeck_chart(pdk.Deck(map_style=None, initial_view_state=view, layers=layers,
                                 tooltip={"text": "risk percentile {risk_percentile}"}))
    st.caption("Orange: GOES-18 fire pixels known at the issue time; red: VIIRS detections; "
               "grey: buildings already inside the known fire area (not scored); coloured: "
               "buildings not yet reached, by risk percentile (bright = top 10%). "
               + ("Palisades scores are out-of-fold development scores."
                  if fire == "Palisades" else "Eaton scores are the single held-out test."))
