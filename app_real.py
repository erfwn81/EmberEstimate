"""Opt-in "real model" pages for the local app (EMBER_REAL_MODEL=1, loopback only).

Shows frozen-model predictions on DINS-labelled Palisades/Eaton records, crops, galleries and
measured tables. Everything is read from local, git-ignored outputs. Maxar imagery is CC BY-NC
4.0 (noncommercial); DINS derivative rights are unresolved, so nothing here may be shared.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
PREDICTIONS = ROOT / "outputs/phase3/predictions"
DATASETS = {"Palisades": ROOT / "data/phase3/emberestimate-palisades-v0.3",
            "Eaton": ROOT / "data/phase3/emberestimate-eaton-v0.1"}
REAL_PAGES = ["Real model · predictions map", "Real model · building inspector",
              "Real model · error galleries", "Real model · metrics"]
LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def allowed():
    address = st.get_option("server.address") or ""
    if address not in LOOPBACK:
        st.error("Real-model mode only runs on a loopback address. Restart with "
                 "`--server.address 127.0.0.1`. Nothing is shown.")
        return False
    st.error("LOCAL-ONLY real data: DINS-labelled records, Maxar imagery (CC BY-NC 4.0, "
             "noncommercial) and research model outputs. Do not share or deploy.")
    return True


@st.cache_data
def predictions(event):
    path = PREDICTIONS / f"{event.lower()}_uniform_naip_predictions.geojson"
    if not path.exists():
        return None
    from shapely.geometry import shape

    rows = []
    for feature in json.loads(path.read_text())["features"]:
        centroid = shape(feature["geometry"]).centroid  # handles MultiPolygon footprints
        properties = feature["properties"]
        rows.append(properties | {"longitude": centroid.x, "latitude": centroid.y,
                                  "flags": ", ".join(properties["flags"])})
    return pd.DataFrame(rows)


def page_map():
    import pydeck as pdk

    event = st.selectbox("Event", list(DATASETS))
    frame = predictions(event)
    if frame is None:
        st.info("No predictions yet: run scripts/predict_phase3_records.py.")
        return
    tiers = st.multiselect("Tiers", ["tier_A", "tier_B", "review"], default=["tier_A", "tier_B"])
    shown = frame[frame["tier"].isin(tiers)]
    left, middle, right = st.columns(3)
    left.metric("Buildings shown", f"{len(shown):,}")
    middle.metric("Predicted destroyed", f"{int((shown['p_destroyed'] >= 0.5).sum()):,}")
    right.metric("DINS destroyed", f"{int((shown['dins_damage'] == 'Destroyed (>50%)').sum()):,}")
    # pydeck serializes the frame to JSON: pass only plain columns (no dict/list cells).
    points = shown[["record_id", "dins_damage", "p_destroyed", "flags", "longitude",
                    "latitude"]].copy()
    points["p_destroyed"] = points["p_destroyed"].round(3)
    points["color"] = [[int(255 * p), int(80 * (1 - p)), int(200 * (1 - p)), 170]
                       for p in points["p_destroyed"]]
    st.pydeck_chart(pdk.Deck(
        map_style=None, initial_view_state=pdk.ViewState(
            latitude=float(points["latitude"].mean()),
            longitude=float(points["longitude"].mean()), zoom=13),
        layers=[pdk.Layer("ScatterplotLayer", points, get_position="[longitude, latitude]",
                          get_fill_color="color", get_radius=6, pickable=True)],
        tooltip={"text": "{record_id}\nDINS: {dins_damage}\nP(destroyed) {p_destroyed}\n{flags}"}))
    st.caption("Colour: P(destroyed) after validation temperature scaling (red = high).")


def page_inspector():
    event = st.selectbox("Event", list(DATASETS), key="inspect_event")
    frame = predictions(event)
    if frame is None:
        st.info("No predictions yet.")
        return
    only = st.radio("Show", ["disagreements with DINS", "all eligible"], horizontal=True)
    eligible = frame[frame["tier"].isin(["tier_A", "tier_B"])]
    if only == "disagreements with DINS":
        dins = eligible["dins_damage"] == "Destroyed (>50%)"
        eligible = eligible[dins != (eligible["p_destroyed"] >= 0.5)]
    if eligible.empty:
        st.info("Nothing to show.")
        return
    record_id = st.selectbox("Record", eligible["record_id"].tolist())
    row = eligible[eligible["record_id"] == record_id].iloc[0]
    crop = DATASETS[event] / "uniform_naip/crops" / f"{record_id}.npz"
    with np.load(crop) as data:
        mask = data["mask"][0].astype(bool)
        images = [np.moveaxis(data[k], 0, -1).copy() for k in ("pre", "post")]
    edge = mask & ~np.pad(mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1]
                          & mask[1:-1, :-2] & mask[1:-1, 2:], 1)
    for image in images:
        image[edge] = (255, 0, 0)
    a, b, c = st.columns(3)
    a.image(images[0], caption=f"Pre ({row['pre_source']})", use_container_width=True)
    b.image(images[1], caption=f"Post ({row['post_source']})", use_container_width=True)
    c.image(mask.astype(np.uint8) * 255, caption="Footprint mask", use_container_width=True)
    st.table(pd.DataFrame({"field": ["DINS label", "P(destroyed)", "predicted",
                                     "calibrated confidence", "tier", "split", "structure",
                                     "association", "flags"],
                           "value": [row["dins_damage"], f"{row['p_destroyed']:.3f}",
                                     row["predicted_class"],
                                     f"{row['calibrated_confidence']:.3f}", row["tier"],
                                     row["split"], row["structure_type"], row["assoc_status"],
                                     row["flags"] or "–"]}))
    st.caption("Imagery: Maxar Open Data (CC BY-NC 4.0) and USDA NAIP. 68 m crops at 0.305 m.")


def page_galleries():
    galleries = sorted((ROOT / "outputs/phase3/errors").glob("*.png")) + sorted(
        (ROOT / "outputs/phase3/label_audit").glob("*.png"))
    if not galleries:
        st.info("No galleries yet.")
        return
    choice = st.selectbox("Gallery", [p.name for p in galleries])
    st.image(str(next(p for p in galleries if p.name == choice)), use_container_width=True)


def page_metrics():
    results = ROOT / "docs/PHASE3_RESULTS.md"
    csv = ROOT / "reports/experiments/phase3_results.csv"
    if csv.exists():
        frame = pd.read_csv(csv)
        columns = ["model", "task", "variant", "seed", "test_set", "records", "macro_f1",
                   "macro_f1_ci_low", "macro_f1_ci_high", "destroyed_recall", "ece"]
        st.dataframe(frame[[c for c in columns if c in frame]], hide_index=True)
    if results.exists():
        st.markdown(results.read_text())


def render_real(page):
    if not allowed():
        return
    {"Real model · predictions map": page_map,
     "Real model · building inspector": page_inspector,
     "Real model · error galleries": page_galleries,
     "Real model · metrics": page_metrics}[page]()
