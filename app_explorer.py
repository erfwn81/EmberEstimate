"""EmberEstimate Explorer: a plain-language, local-only window into the research models.

Run (loopback only; it shows restricted imagery and inspection records):
    PYTHONPATH=src .venv/bin/python -m streamlit run app_explorer.py --server.address 127.0.0.1
Data comes from scripts/build_explorer_data.py (outputs/explorer/, git-ignored).
"""

import json
import random
import time
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

from emberestimate import explorer as ex

ROOT = Path(__file__).resolve().parent
OUT = ROOT / ex.OUT
REPORTS = ROOT / "reports/active_fire"
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
COLOURS = {"Destroyed": "#e0301e", "Not destroyed": "#2ca25f",
           "Damaged": "#f39c12",
           "No damage": "#2ca25f", "Not inspected": "#9e9e9e", "right": "#2ca25f",
           "wrong": "#e0301e", "partial": "#f39c12", "unknown": "#9e9e9e"}
RESULT_WORDS = {"right": "Model was right", "wrong": "Model was wrong",
                "partial": "Partly damaged (model can't say 'partly')", "unknown": "Not inspected"}

st.set_page_config(page_title="EmberEstimate Explorer", page_icon="🔥", layout="wide")
st.markdown("""
<style>
.card{border-radius:14px;padding:16px 18px;margin-bottom:10px;
      border:1px solid rgba(128,128,128,.25);background:rgba(128,128,128,.07)}
.card h3{margin:0 0 4px 0;font-size:15px;font-weight:600;opacity:.75}
.card .big{font-size:24px;font-weight:700;line-height:1.2}
.card .small{font-size:14px;opacity:.85}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;color:#fff;font-weight:600;
      font-size:13px;margin-right:6px}
.legend span{display:inline-block;margin-right:16px;font-size:14px}
.dot{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;
     vertical-align:middle}
</style>""", unsafe_allow_html=True)


def card(title: str, big: str, small: str = "", colour: str | None = None):
    style = f"border-left:6px solid {colour};" if colour else ""
    st.markdown(f'<div class="card" style="{style}"><h3>{title}</h3><div class="big">{big}</div>'
                f'<div class="small">{small}</div></div>', unsafe_allow_html=True)


def legend(items: dict[str, str]):
    st.markdown('<div class="legend">' + "".join(
        f'<span><span class="dot" style="background:{c}"></span>{label}</span>'
        for label, c in items.items()) + "</div>", unsafe_allow_html=True)


def guard() -> bool:
    if (st.get_option("server.address") or "") not in LOOPBACK:
        st.error("This app shows restricted satellite photos and inspection records, so it only "
                 "runs on your own computer. Restart it with `--server.address 127.0.0.1`.")
        return False
    if not (OUT / "palisades_houses.parquet").exists():
        st.warning("The app's data is not built yet. Run "
                   "`PYTHONPATH=src .venv/bin/python scripts/build_explorer_data.py` first.")
        return False
    return True


# --------------------------------------------------------------------------- data
@st.cache_data
def houses(fire: str) -> pd.DataFrame:
    frame = pd.read_parquet(OUT / f"{ex.FIRES[fire]['key']}_houses.parquet")
    frame["result_words"] = frame["result"].map(RESULT_WORDS)
    frame["sure_pct"] = (frame["confidence"] * 100).round(0)
    return frame


@st.cache_data
def basemap(fire: str, kind: str):
    key = ex.FIRES[fire]["key"]
    meta = json.loads((OUT / f"{key}_basemap.json").read_text())
    image = np.asarray(Image.open(OUT / f"{key}_basemap_{kind}.jpg"))
    return image, tuple(meta["bounds"]), meta["resolution"]


@st.cache_data
def small_basemap(fire: str, kind: str, width: int = 1400):
    """Basemap resized for animation frames (lighter to send, same bounds)."""
    image, bounds, resolution = basemap(fire, kind)
    factor = image.shape[1] / width
    height = int(round(image.shape[0] / factor))
    small = np.asarray(Image.fromarray(image).resize((width, height), Image.BILINEAR))
    return small, bounds, resolution * factor


@st.cache_resource
def tiles(fire: str, kind: str):
    blocks = ROOT / ex.FIRES[fire]["blocks"]
    if kind == "pre":
        return ex.TileIndex(blocks / "naip_pre")
    return ex.TileIndex(blocks / "maxar_post", blocks / "maxar_post_fill")


@st.cache_data(max_entries=64)
def window_image(fire: str, kind: str, bounds: tuple, resolution: float):
    return ex.prettify(tiles(fire, kind).window(bounds, resolution), stretch=(kind == "post"))


@st.cache_data
def forecast(fire: str):
    key = ex.FIRES[fire]["key"]
    path = OUT / f"{key}_forecast.parquet"
    if not path.exists():
        return None, None
    table = pd.read_parquet(path)
    region = pd.read_parquet(OUT / f"{key}_region.parquet")
    return table, region


@st.cache_data
def detections(fire: str):
    path = ROOT / f"data/active_fire/detections_{ex.FIRES[fire]['key']}.pkl"
    return pd.read_pickle(path) if path.exists() else None


@st.cache_data
def report(name: str):
    path = REPORTS / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


# --------------------------------------------------------------------------- map
def satellite_map(points: pd.DataFrame, image: np.ndarray, bounds, colour_field: str,
                  colour_map: dict, tooltip: list, key: str, width: int = 1050,
                  size: float = 14, selectable: bool = True, highlight: str | None = None,
                  extra: pd.DataFrame | None = None):
    """Clickable map: satellite photo background (no WebGL needed) + coloured houses."""
    x0, y0, x1, y1 = bounds
    height = int(width * (y1 - y0) / (x1 - x0))
    xs = alt.Scale(domain=[x0, x1], nice=False, zero=False)
    ys = alt.Scale(domain=[y0, y1], nice=False, zero=False)
    picture = pd.DataFrame({"x": [x0], "x2": [x1], "y": [y1], "y2": [y0],
                            "url": [ex.to_data_url(image, quality=80)]})
    background = alt.Chart(picture).mark_image(aspect=False, align="left",
                                               baseline="top").encode(
        x=alt.X("x:Q", scale=xs, axis=None), x2="x2:Q",
        y=alt.Y("y:Q", scale=ys, axis=None), y2="y2:Q", url="url:N")
    domain, colours = list(colour_map), list(colour_map.values())
    pick = alt.selection_point(name="pick", fields=["record_id"], on="click", clear="dblclick")
    points = points[points["x"].between(x0, x1) & points["y"].between(y0, y1)]
    layer = alt.Chart(points).mark_circle(size=size, opacity=0.9, stroke="black",
                                          strokeWidth=0.3, clip=True).encode(
        x=alt.X("x:Q", scale=xs, axis=None), y=alt.Y("y:Q", scale=ys, axis=None),
        color=alt.Color(f"{colour_field}:N", scale=alt.Scale(domain=domain, range=colours),
                        legend=None),
        tooltip=tooltip)
    if selectable:
        layer = layer.add_params(pick)
    layers = [background, layer]
    if extra is not None and len(extra):
        layers.append(alt.Chart(extra).mark_point(size=size * 6, shape="circle", filled=False,
                                                  strokeWidth=2, color="#ffe600",
                                                  clip=True).encode(
            x=alt.X("x:Q", scale=xs, axis=None), y=alt.Y("y:Q", scale=ys, axis=None)))
    if highlight is not None:
        chosen = points[points["record_id"] == highlight]
        if len(chosen):
            layers.append(alt.Chart(chosen).mark_point(size=400, shape="diamond", filled=False,
                                                       strokeWidth=3, color="#00e5ff").encode(
                x=alt.X("x:Q", scale=xs, axis=None), y=alt.Y("y:Q", scale=ys, axis=None)))
    chart = alt.layer(*layers).properties(width=width, height=height).configure_view(
        strokeWidth=0)
    if selectable:
        event = st.altair_chart(chart, on_select="rerun", key=key, use_container_width=False)
        picked = (event or {}).get("selection", {}).get("pick", [])
        return picked[0]["record_id"] if picked else None
    st.altair_chart(chart, key=key, use_container_width=False)
    return None


def zoom_bounds(x: float, y: float, half_width: float = 1200, half_height: float = 800):
    return (x - half_width, y - half_height, x + half_width, y + half_height)


# --------------------------------------------------------------------------- pages
def page_start():
    st.title("🔥 EmberEstimate Explorer")
    st.markdown("#### What happened to the houses in the January 2025 Los Angeles fires, "
                "and how well can computers tell?")
    left, right = st.columns(2)
    with left:
        card("Model 1 · Damage detector",
             "Looks at satellite photos taken after the fire",
             "…and says, house by house, whether it was <b>destroyed</b>. We compare every "
             "answer with what CAL FIRE inspectors recorded on the ground.", "#e0301e")
    with right:
        card("Model 2 · Fire-spread warning (experimental)",
             "Watches the fire from space while it burns",
             "…using weather satellites and wind forecasts, and ranks the homes the fire "
             "hasn't reached yet by how likely they are to be lost.", "#f39c12")
    st.markdown("### Where to start")
    a, b, c, d = st.columns(4)
    with a:
        st.page_link(PAGES["map"], label="**Damage map** – see every house", icon="🗺️")
        st.caption("Colour houses by what the model said, what inspectors found, or where "
                   "the model was wrong. Click any house.")
    with b:
        st.page_link(PAGES["house"], label="**House details** – before & after", icon="🏡")
        st.caption("Real satellite photos before and after, the model's answer and the "
                   "inspectors' answer side by side.")
    with c:
        st.page_link(PAGES["replay"], label="**Fire replay** – hour by hour", icon="⏯️")
        st.caption("Watch the fire spread as satellites saw it, and which homes the warning "
                   "model flagged.")
    with d:
        st.page_link(PAGES["quiz"], label="**Beat the model** – a quiz", icon="🎯")
        st.caption("Look at the photos yourself and guess. Can you beat the computer?")
    st.markdown("### The two fires")
    cols = st.columns(2)
    for column, (name, spec) in zip(cols, ex.FIRES.items(), strict=True):
        frame = houses(name)
        with column:
            card(name, f"{len(frame):,} buildings inspected",
                 f"Started {spec['started']} · {spec['where']} · "
                 f"{(frame['outcome'] == 'Destroyed').sum():,} recorded as destroyed")
    st.info("Research tool only. It is not an evacuation, insurance, engineering or property "
            "decision tool, and \"no visible damage\" in a photo does not prove a house is "
            "undamaged.", icon="ℹ️")


def page_map():
    st.title("🗺️ Damage map")
    st.caption("Every dot is a building that CAL FIRE inspected after the fire. Click a dot to "
               "see that house; double-click empty space to clear.")
    top = st.columns([1, 2, 1.3])
    fire = top[0].segmented_control("Fire", list(ex.FIRES), default="Palisades",
                                    key="map_fire") or "Palisades"
    mode = top[1].segmented_control(
        "Colour houses by", ["What the model said", "What inspectors found", "Right or wrong?"],
        default="Right or wrong?", key="map_mode") or "Right or wrong?"
    photo = top[2].segmented_control("Satellite photo", ["After the fire", "Before the fire"],
                                     default="After the fire", key="map_photo") or \
        "After the fire"
    options = st.columns(3)
    fair = options[0].toggle("Only houses the model never saw", value=True,
                             help="Palisades houses used to train the model are hidden, so you "
                                  "see a fair test. Eaton houses were never seen at all.")
    good = options[1].toggle("Hide houses with photo problems", value=True,
                             help="Hides houses whose photos failed the automatic quality check.")
    zoom = options[2].toggle("Zoom in around the selected house",
                             value=bool(st.session_state.get("zoom_map")), key="zoom_map")
    frame = houses(fire)
    shown = frame[(frame["fair_test"] | (not fair)) & (frame["tier"].isin(["tier_A", "tier_B"])
                                                      | (not good))]
    kind = "post" if photo == "After the fire" else "pre"
    selected = st.session_state.get("house")
    selected_row = None
    if selected and selected["fire"] == fire:
        match = frame[frame["record_id"] == selected["record_id"]]
        selected_row = match.iloc[0] if len(match) else None
    if zoom and selected_row is not None:
        bounds = zoom_bounds(selected_row["x"], selected_row["y"])
        image = window_image(fire, kind, bounds, 2.0)
        shown = shown[(shown["x"].between(bounds[0], bounds[2]))
                      & (shown["y"].between(bounds[1], bounds[3]))]
        size = 60
    else:
        image, bounds, _ = basemap(fire, kind)
        size = 14
        if zoom:
            st.caption("Select a house first (click a dot), then zoom in.")
    if mode == "What the model said":
        field, colours = "verdict", {"Destroyed": COLOURS["Destroyed"],
                                     "Not destroyed": COLOURS["Not destroyed"]}
    elif mode == "What inspectors found":
        field, colours = "outcome", {k: COLOURS[k] for k in
                                     ("Destroyed", "Damaged", "No damage", "Not inspected")}
    else:
        field, colours = "result_words", {RESULT_WORDS[k]: COLOURS[k] for k in RESULT_WORDS}
    legend(colours)
    points = shown[["record_id", "x", "y", "verdict", "outcome", "result_words", "sure_pct",
                    "structure_type", "objectid"]].assign(
        structure_type=lambda f: f["structure_type"].map(ex.building_words))
    tooltip = [alt.Tooltip("objectid:Q", title="Inspection #"),
               alt.Tooltip("verdict:N", title="Model says"),
               alt.Tooltip("sure_pct:Q", title="Model sureness %"),
               alt.Tooltip("outcome:N", title="Inspectors found"),
               alt.Tooltip("structure_type:N", title="Building")]
    clicked = satellite_map(points, image, bounds, field, colours, tooltip,
                            key=f"map_{fire}_{zoom}", size=size,
                            highlight=selected_row["record_id"] if selected_row is not None
                            else None)
    if clicked and (not selected or selected["record_id"] != clicked):
        st.session_state["house"] = {"fire": fire, "record_id": clicked}
        st.rerun()
    destroyed_model = int(shown["model_destroyed"].sum())
    destroyed_true = int((shown["outcome"] == "Destroyed").sum())
    agree = (shown["result"] == "right").sum() / max(
        shown["result"].isin(["right", "wrong"]).sum(), 1)
    cols = st.columns(4)
    cols[0].metric("Houses shown", f"{len(shown):,}")
    cols[1].metric("Model said destroyed", f"{destroyed_model:,}")
    cols[2].metric("Inspectors said destroyed", f"{destroyed_true:,}")
    cols[3].metric("Model agreed with inspectors", f"{agree:.0%}",
                   help="Among houses that were destroyed or undamaged. Partly damaged houses "
                        "are counted separately because the model only answers yes/no.")
    if selected_row is not None:
        st.divider()
        house_summary(selected_row)
        if st.button("Open full house details →", type="primary"):
            st.switch_page(PAGES["house"])


def house_summary(row):
    a, b, c = st.columns(3)
    with a:
        card("🤖 The model says", row["verdict"],
             f"{ex.sureness_words(row['confidence'])} ({row['confidence']:.0%})",
             COLOURS[row["verdict"]])
    with b:
        card("📋 Inspectors found", row["outcome"], row["dins_damage"] or "",
             COLOURS[row["outcome"]])
    with c:
        icon = {"right": "✅", "wrong": "❌", "partial": "🟠", "unknown": "❔"}[row["result"]]
        card("Result", f"{icon} {RESULT_WORDS[row['result']]}", row["seen_text"],
             COLOURS[row["result"]])


def choose_house(fire: str, frame: pd.DataFrame, which: str):
    pool = frame[frame["fair_test"] & frame["tier"].isin(["tier_A", "tier_B"])]
    pool = {"random": pool, "wrong": pool[pool["result"] == "wrong"],
            "right": pool[pool["result"] == "right"],
            "partial": pool[pool["result"] == "partial"],
            "unsure": pool[pool["confidence"] < 0.8]}[which]
    if len(pool):
        st.session_state["house"] = {"fire": fire,
                                     "record_id": pool.sample(1).iloc[0]["record_id"]}


def page_house():
    st.title("🏡 House details")
    current = st.session_state.get("house")
    top = st.columns([1, 1.2, 4])
    fire = top[0].segmented_control("Fire", list(ex.FIRES),
                                    default=current["fire"] if current else "Palisades",
                                    key="house_fire") or "Palisades"
    frame = houses(fire)
    number = top[1].number_input("Inspection #", min_value=0, step=1, value=None,
                                 placeholder="type a number", key="house_number")
    with top[2]:
        st.write("Pick a house for me:")
        buttons = st.columns(5)
        for column, (label, which, tip) in zip(buttons, [
                ("🎲 Any", "random", "Any house the model never saw"),
                ("❌ Wrong", "wrong", "A house where the model disagreed with inspectors"),
                ("✅ Right", "right", "A house where the model agreed with inspectors"),
                ("🟠 Partly", "partial", "A house inspectors recorded as partly damaged"),
                ("🤔 Unsure", "unsure", "A house where the model was less than 80% sure")],
                strict=True):
            if column.button(label, use_container_width=True, help=tip):
                choose_house(fire, frame, which)
                st.rerun()
    if number:
        match = frame[frame["objectid"] == int(number)]
        if len(match):
            st.session_state["house"] = {"fire": fire, "record_id": match.iloc[0]["record_id"]}
        else:
            st.warning(f"No inspected building #{int(number)} in {fire}.")
    current = st.session_state.get("house")
    if not current or current["fire"] != fire:
        choose_house(fire, frame, "random")
        current = st.session_state["house"]
    row = frame[frame["record_id"] == current["record_id"]].iloc[0]
    st.subheader(f"Inspection #{row['objectid']} · {fire} · "
                 f"{ex.building_words(row['structure_type'])}")
    house_summary(row)
    if row["result"] == "partial":
        st.caption("This model answers only \"destroyed\" or \"not destroyed\". Inspectors "
                   "recorded partial damage here, which the photos often cannot show.")

    st.markdown("### Satellite photos")
    before_text = ex.photo_source(row["pre_source"] or "naip", row["pre_date"])
    after_text = ex.photo_source(row["post_source"], row["post_date"])
    tabs = st.tabs(["↔️ Before / after slider", "🖼️ Side by side", "🔭 Neighbourhood view"])
    outline = st.toggle("Outline the building in yellow", value=True)
    with tabs[0]:
        before, after = ex.crop_images(ROOT / row["crop_path"], show_outline=outline)
        components.html(ex.before_after_html(ex.to_data_url(before), ex.to_data_url(after)),
                        height=520)
        st.caption(f"68 m × 68 m around the building. Before: {before_text}. "
                   f"After: {after_text}.")
    with tabs[1]:
        a, b = st.columns(2)
        a.image(before, caption=f"BEFORE · {before_text}", use_container_width=True)
        b.image(after, caption=f"AFTER · {after_text}", use_container_width=True)
    with tabs[2]:
        half = st.select_slider("How far to zoom out", options=[100, 200, 400],
                                value=200, format_func=lambda v: f"{2 * v} m wide")
        bounds = (row["x"] - half, row["y"] - half, row["x"] + half, row["y"] + half)
        resolution = max(0.6, 2 * half / 700)
        images = []
        for kind in ("pre", "post"):
            image = window_image(fire, kind, bounds, resolution)
            if outline and row["footprint_wkt"]:
                image = ex.outline(image, ex.footprint_rings_px(row["footprint_wkt"], bounds,
                                                                resolution), width=3)
            images.append(image)
        a, b = st.columns(2)
        a.image(images[0], caption=f"BEFORE · {before_text}", use_container_width=True)
        b.image(images[1], caption=f"AFTER · {after_text}", use_container_width=True)
        neighbours = frame[frame["x"].between(bounds[0], bounds[2])
                           & frame["y"].between(bounds[1], bounds[3])]
        st.caption(f"{len(neighbours)} inspected buildings in this view: "
                   f"{(neighbours['outcome'] == 'Destroyed').sum()} destroyed, "
                   f"{(neighbours['outcome'] == 'Damaged').sum()} damaged, "
                   f"{(neighbours['outcome'] == 'No damage').sum()} undamaged.")

    st.markdown("### During the fire")
    house_timeline(fire, row)
    notes = ex.flag_sentences(row["flags"], row["tier"])
    st.markdown("### Things to keep in mind")
    for sentence in notes + [row["seen_text"]]:
        st.markdown(f"- {sentence}")
    with st.expander("Technical details"):
        st.write({"inspection #": int(row["objectid"]), "record id": row["record_id"],
                  "DINS label": row["dins_damage"], "P(destroyed)": round(row["p_destroyed"], 4),
                  "P(damaged) from 3-class model": None if pd.isna(row["p_damaged"])
                  else round(row["p_damaged"], 4),
                  "quality tier": row["tier"], "split": row["split"], "flags": row["flags"]})


def house_timeline(fire: str, row):
    table, _ = forecast(fire)
    if table is None:
        st.caption("Fire-spread data not built.")
        return
    mine = table[table["record_id"] == row["objectid"]].sort_values("issue")
    if mine.empty:
        st.caption("This building is not in the fire-spread study (it covers homes only).")
        return
    reached = mine[mine["reached"]]
    first = reached["issue"].iloc[0] if len(reached) else None
    at_risk = mine[~mine["reached"] & mine["risk_model_pct"].notna()].copy()
    if first is not None:
        st.markdown(f"🛰️ Satellites first placed this home **inside the fire area** in the "
                    f"forecast of **{ex.local_time(first)}** (local time).")
    else:
        st.markdown("🛰️ Satellites never placed this home inside the detected fire area in the "
                    "first 36 hours.")
    if at_risk.empty:
        st.caption("It was already inside the fire area at the first forecast, so it was never "
                   "ranked.")
        return
    last = at_risk.iloc[-1]
    st.markdown(f"🔥 Last warning before that: the fire-spread model ranked it more at risk than "
                f"**{last['risk_model_pct']:.0f}%** of the homes not yet reached "
                f"({ex.local_time(last['issue'])}).")
    at_risk["time"] = at_risk["issue"].dt.tz_convert(ex.LOCAL_TIME).dt.tz_localize(None)
    at_risk["Warning model"] = at_risk["risk_model_pct"]
    at_risk["Distance to fire only"] = at_risk["risk_distance_pct"]
    if len(at_risk) < 2:
        return
    long = at_risk.melt(id_vars="time", value_vars=["Warning model", "Distance to fire only"],
                        var_name="ranked by", value_name="risk")
    y_axis = alt.Y("risk:Q", scale=alt.Scale(domain=[0, 100]),
                   title="More at risk than … % of homes")
    chart = alt.Chart(long).mark_line(point=True).encode(
        x=alt.X("time:T", title="Local time"), y=y_axis,
        color=alt.Color("ranked by:N", title="Ranked by",
                        scale=alt.Scale(domain=["Warning model", "Distance to fire only"],
                                        range=["#e0301e", "#9e9e9e"])),
        tooltip=["time:T", "ranked by:N", alt.Tooltip("risk:Q", format=".0f")])
    rule = alt.Chart(pd.DataFrame({"risk": [90]})).mark_rule(strokeDash=[4, 4],
                                                             color="#999").encode(y=y_axis)
    st.altair_chart((chart + rule).properties(height=220), use_container_width=True)
    st.caption("Higher = more urgent. Above the dashed line = in the top 10% \"warning list\".")


def page_replay():
    st.title("⏯️ Fire replay")
    st.caption("Hour by hour, what weather satellites saw and which homes the warning model "
               "would have flagged. Orange squares: fire seen by GOES-18 (coarse, every 5 "
               "minutes). Red dots: fire seen by VIIRS (sharper, a few times a day).")
    top = st.columns([1, 2, 2])
    fire = top[0].segmented_control("Fire", list(ex.FIRES), default="Palisades",
                                    key="replay_fire") or "Palisades"
    ranking = top[1].segmented_control("Warning list ranked by",
                                       ["Warning model", "Distance to fire only"],
                                       default="Warning model", key="replay_rank") or \
        "Warning model"
    reveal = top[2].toggle("Reveal what really happened", value=False)
    table, region = forecast(fire)
    seen = detections(fire)
    if table is None or seen is None:
        st.warning("Fire-spread data not built yet.")
        return
    issues = sorted(table["issue"].unique())
    labels = {i: ex.local_time(i) for i in issues}
    state_key = f"replay_index_{fire}"
    pending = st.session_state.pop("replay_pending", None)
    if pending and pending[0] == fire:
        st.session_state[f"slider_{fire}"] = issues[pending[1]]
    index = st.session_state.get(state_key, 0)
    controls = st.columns([6, 1, 1])
    chosen = controls[0].select_slider("Time (Los Angeles)", options=issues, value=issues[index],
                                       format_func=lambda i: labels[i], key=f"slider_{fire}")
    index = issues.index(chosen)
    play = controls[1].button("▶ Play", use_container_width=True)
    if controls[2].button("⏮ Start", use_container_width=True):
        st.session_state[state_key] = 0
        st.session_state["replay_pending"] = (fire, 0)
        st.rerun()
    image, bounds, resolution = small_basemap(fire, "pre")
    clock_box, frame_box, story_box, metric_box = st.empty(), st.empty(), st.empty(), st.empty()
    column = "risk_model_pct" if ranking == "Warning model" else "risk_distance_pct"
    region_xy = region.set_index("record_id")

    def draw(i):
        issue = issues[i]
        now = table[table["issue"] == issue].join(region_xy, on="record_id")
        known = seen[seen["available"] <= issue]
        picture = ex.fire_overlay(ex.dim(image, 0.8), bounds, resolution, known)
        at_risk = now[~now["reached"]].copy()
        at_risk["top10"] = at_risk[column] >= 90
        if reveal:
            at_risk["status"] = np.where(at_risk["destroyed"] == 1, "Later destroyed",
                                         "Survived")
            colours = {"Already in fire area": "#bdbdbd", "Later destroyed": "#e0301e",
                       "Survived": "#2ca25f"}
        else:
            at_risk["status"] = np.where(at_risk["top10"], "Top 10% warning",
                                         "Lower risk")
            colours = {"Already in fire area": "#bdbdbd", "Top 10% warning": "#ff2d55",
                       "Lower risk": "#4fc3f7"}
        reached = now[now["reached"]].assign(status="Already in fire area")
        points = pd.concat([reached, at_risk])[["x", "y", "status"]].round(0)
        points["record_id"] = 0
        clock_box.markdown(f"### 🕐 {labels[issue]}")
        with frame_box.container():
            legend(colours)
            satellite_map(points, picture, bounds, "status", colours,
                          [alt.Tooltip("status:N", title="Status")],
                          key=f"replay_map_{fire}_{i}_{reveal}_{ranking}", size=10,
                          selectable=False,
                          extra=at_risk[at_risk["top10"]][["x", "y"]].round(0) if reveal
                          else None)
        warned = at_risk[at_risk["top10"]]
        rate_all = at_risk["destroyed"].mean() if len(at_risk) else float("nan")
        rate_warned = warned["destroyed"].mean() if len(warned) else float("nan")
        story = (f"**{labels[issue]}.** Satellites have seen fire at {len(known):,} spots. "
                 f"**{len(reached):,}** homes are already inside the fire area; "
                 f"**{len(at_risk):,}** have not been reached yet, and the top 10% "
                 f"(**{len(warned):,}** homes) are on the warning list.")
        if reveal and len(warned):
            story += (f" In hindsight, **{rate_warned:.0%}** of the warned homes were destroyed, "
                      f"compared with **{rate_all:.0%}** of all homes not yet reached"
                      + (" — the warning list helped." if rate_warned > rate_all * 1.2 else
                         " — the warning list did not do much better than chance here."))
            story += " Yellow rings mark the warned homes."
        story_box.markdown(story)
        with metric_box.container():
            cols = st.columns(3)
            cols[0].metric("Already in fire area", f"{len(reached):,}")
            cols[1].metric("Not reached yet", f"{len(at_risk):,}")
            cols[2].metric("On the warning list", f"{len(warned):,}")

    if play:
        start = 0 if index >= len(issues) - 1 else index
        for i in range(start, len(issues)):
            draw(i)
            st.session_state[state_key] = i
            time.sleep(1.5)
        st.session_state["replay_pending"] = (fire, len(issues) - 1)
    else:
        draw(index)
        st.session_state[state_key] = index
    st.caption("Palisades rankings are tested with the model never seeing the area it scores "
               "(cross-validation). Eaton rankings come from a model trained only on Palisades. "
               "Homes not visited by inspectors are counted as survived (an assumption).")


def page_quiz():
    st.title("🎯 Beat the model")
    st.caption("Look at the before and after photos and decide: was this house destroyed? "
               "All quiz houses are ones the model never saw while learning.")
    quiz = st.session_state.setdefault("quiz", {"you": 0, "model": 0, "rounds": 0,
                                                "house": None, "answered": None})
    fire = st.segmented_control("Fire", ["Both", *ex.FIRES], default="Both",
                                key="quiz_fire") or "Both"
    if quiz["house"] is None:
        names = list(ex.FIRES) if fire == "Both" else [fire]
        name = random.choice(names)
        frame = houses(name)
        pool = frame[frame["fair_test"] & frame["tier"].isin(["tier_A", "tier_B"])
                     & frame["outcome"].isin(["Destroyed", "No damage"])]
        quiz["house"] = (name, pool.sample(1).iloc[0]["record_id"])
        quiz["answered"] = None
    name, record_id = quiz["house"]
    row = houses(name).set_index("record_id").loc[record_id]
    before, after = ex.crop_images(ROOT / row["crop_path"], show_outline=True, size=380)
    a, b = st.columns(2)
    a.image(before, caption="BEFORE the fire", use_container_width=True)
    b.image(after, caption="AFTER the fire (the yellow outline is the house)",
            use_container_width=True)
    if quiz["answered"] is None:
        c1, c2 = st.columns(2)
        guess = None
        if c1.button("🔥 Destroyed", use_container_width=True, type="primary"):
            guess = True
        if c2.button("🏠 Not destroyed", use_container_width=True):
            guess = False
        if guess is not None:
            truth = row["outcome"] == "Destroyed"
            quiz["you"] += int(guess == truth)
            quiz["model"] += int(bool(row["model_destroyed"]) == truth)
            quiz["rounds"] += 1
            quiz["answered"] = guess
            st.rerun()
    else:
        truth = row["outcome"] == "Destroyed"
        you_right = quiz["answered"] == truth
        model_right = bool(row["model_destroyed"]) == truth
        x, y, z = st.columns(3)
        with x:
            card("You said", "Destroyed" if quiz["answered"] else "Not destroyed",
                 "✅ right" if you_right else "❌ wrong",
                 COLOURS["right" if you_right else "wrong"])
        with y:
            card("The model said", row["verdict"],
                 ("✅ right" if model_right else "❌ wrong")
                 + f" · {ex.sureness_words(row['confidence'])}",
                 COLOURS["right" if model_right else "wrong"])
        with z:
            card("Inspectors found", row["outcome"], f"{name} · inspection #{row['objectid']}",
                 COLOURS[row["outcome"]])
        if st.button("Next house →", type="primary"):
            quiz["house"] = None
            st.rerun()
    st.divider()
    s1, s2, s3 = st.columns(3)
    s1.metric("Rounds", quiz["rounds"])
    s2.metric("Your score", f"{quiz['you']}/{quiz['rounds']}")
    s3.metric("Model's score", f"{quiz['model']}/{quiz['rounds']}")


def page_scores():
    st.title("📊 How good is it?")
    st.markdown("## Model 1 · Damage detector (photos after the fire)")
    st.caption("Counted only on houses the model never saw while learning, with good-quality "
               "photos. \"Right\" means it agreed with the CAL FIRE inspectors.")
    cols = st.columns(2)
    for column, name in zip(cols, ex.FIRES, strict=True):
        r = ex.report_card(houses(name))
        with column:
            st.markdown(f"### {name}")
            card("Overall", f"Right on {r['accuracy'] * 100:.0f} of every 100 houses",
                 f"{r['houses']:,} houses checked", "#2ca25f")
            card("Destroyed houses found",
                 f"Found {r['destroyed_caught'] * 100:.0f}% of them",
                 f"out of {r['destroyed']:,} houses inspectors recorded as destroyed",
                 "#e0301e")
            card("When it says \"destroyed\"",
                 f"It is right {r['said_destroyed_correct'] * 100:.0f}% of the time",
                 f"it said destroyed {r['said_destroyed']:,} times", "#e0301e")
            card("Partly damaged houses (the hard part)",
                 f"{r['damaged']:,} houses",
                 f"Inspectors recorded partial damage. The model called "
                 f"{r['damaged_called_destroyed'] * 100:.0f}% of them destroyed and the rest "
                 "not destroyed. Light damage is usually invisible from space.", "#f39c12")
    st.markdown("## Model 2 · Fire-spread warning (during the fire)")
    test = report("eaton_test")
    if test:
        regional = test["populations"]["regional"]["models"]
        dins = test["populations"]["dins"]["models"]
        a, b = st.columns(2)
        with a:
            card("Which neighbourhoods will burn? (Eaton, never seen)",
                 f"{regional['SD_hgb']['macro_roc_auc'] * 100:.0f}% "
                 f"(coin flip = 50%)",
                 "Pick one home that was later destroyed and one that survived, among homes "
                 "the fire hadn't reached yet: the model ranks the destroyed one higher this "
                 f"often. Simply using distance to the fire gets "
                 f"{regional['distance_rank']['macro_roc_auc'] * 100:.0f}%.", "#f39c12")
        with b:
            card("Which inspected house inside the burn area survives?",
                 f"{dins['SD_hgb']['macro_roc_auc'] * 100:.0f}% (close to a coin flip)",
                 "Among houses inside the area that eventually burned, satellite fire data "
                 "and wind forecasts could not tell which ones would survive. That probably "
                 "depends on things satellites don't see: building materials, cleared space "
                 "around the house, and firefighters.", "#9e9e9e")
        st.caption("Tested once on the Eaton fire after all choices were fixed on Palisades. "
                   "Probabilities did not carry over between fires, so the app shows rankings.")
    st.markdown("## What can go wrong")
    st.markdown(
        "- Inspectors' records themselves contain some mistakes (for example, a record pinned "
        "to the neighbouring building).\n"
        "- Trees, smoke, shadows and slightly misaligned photos can hide damage.\n"
        "- Interior damage, smoke damage and damage to walls are invisible from above.\n"
        "- Everything here is about two fires in January 2025; other places and seasons were "
        "not tested.")


def page_help():
    st.title("❓ Help and glossary")
    st.markdown("""
**CAL FIRE inspection (DINS).** After a fire, inspectors visit buildings and record damage:
*No damage*, *Affected* (1–9%), *Minor* (10–25%), *Major* (26–50%) or *Destroyed* (more than
50%). This app groups Affected, Minor and Major as **Damaged**.

**Damage detector.** A neural network (ResNet-18) that looks at a 68 m × 68 m satellite photo
taken after the fire and answers *destroyed* or *not destroyed*, with how sure it is.

**Never seen / fair test.** The damage detector learned from part of the Palisades houses. A
fair test uses houses it never saw: the rest of Palisades, and every Eaton house.

**Fire-spread warning.** At each hour, it uses only what was known then: where weather
satellites (GOES-18 every 5 minutes, VIIRS a few times a day) had detected fire, and the wind
forecast. It ranks the homes the fire hadn't reached yet.

**Top 10% warning list.** The tenth of not-yet-reached homes that the warning model ranks as
most at risk at that hour.

**Photos.** *Before*: USDA NAIP aerial photos (spring 2024, 0.6 m detail). *After*: Maxar
satellite photos (10–16 January 2025, 0.3 m detail). Maxar photos are licensed for
non-commercial use only.

**Privacy.** No addresses or owner names are stored. Houses are identified by their CAL FIRE
inspection number only. Keep this app on your own computer.
""")


PAGES = {
    "start": st.Page(page_start, title="Start here", icon="🏠", default=True),
    "map": st.Page(page_map, title="Damage map", icon="🗺️", url_path="map"),
    "house": st.Page(page_house, title="House details", icon="🏡", url_path="house"),
    "replay": st.Page(page_replay, title="Fire replay", icon="⏯️", url_path="replay"),
    "quiz": st.Page(page_quiz, title="Beat the model", icon="🎯", url_path="quiz"),
    "scores": st.Page(page_scores, title="How good is it?", icon="📊", url_path="scores"),
    "help": st.Page(page_help, title="Help", icon="❓", url_path="help"),
}

if guard():
    st.sidebar.markdown("### 🔥 EmberEstimate Explorer")
    st.sidebar.caption("January 2025 Palisades and Eaton fires · research use only · "
                       "runs on your computer")
    st.navigation(list(PAGES.values())).run()
