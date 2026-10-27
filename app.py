"""Local research application. Default data and probabilities are entirely fictional."""

import json
import os
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

from ember_estimate.demo import CLASSES, WARNING, demo_images, demo_records
from ember_estimate.loss import aggregate_losses, estimate_loss

ROOT = Path(__file__).resolve().parent
PAGES = [
    "Project overview",
    "Event map",
    "Building inspection",
    "Model performance",
    "Efficiency results",
    "Loss-estimation assumptions",
    "Data sources and licenses",
    "Responsible use",
]
st.set_page_config(page_title="EmberEstimate · Research", page_icon="🔥", layout="wide")
st.title("EmberEstimate")
st.caption("Wildfire building damage · research and review workspace")
st.warning(WARNING)
local = os.getenv("EMBER_LOCAL_QC") == "1"
page = st.sidebar.radio("Workspace", PAGES)
st.sidebar.caption("Local workspace · no automatic insurance or engineering decisions")


@st.cache_data
def local_records():
    dataset = ROOT / "data/processed/emberestimate-pilot-v0.1"
    source = json.loads((dataset / "records.json").read_text())
    from shapely import wkt

    rows = []
    for row in source:
        geometry = wkt.loads(row["footprint_wkt"]) if row.get("footprint_wkt") else None
        latitude, longitude = None, None
        if geometry is not None:
            from rasterio.warp import transform

            x, y = transform(
                "EPSG:32611", "EPSG:4326", [geometry.centroid.x], [geometry.centroid.y]
            )
            longitude, latitude = x[0], y[0]
        rows.append(
            {
                "id": row["record_id"],
                "event": "Eaton" if row["fire_id"].startswith("eaton") else "Palisades",
                "structure_type": row["structure_type_original"],
                "damage": "No model prediction",
                "confidence": None,
                "synthetic": False,
                "local_row": row,
                "prediction": None,
                "latitude": latitude,
                "longitude": longitude,
            }
        )
    return rows


if local:
    st.error(
        "LOCAL-ONLY QC data. Source rights remain restricted or unresolved. "
        "Keep this server on loopback; do not share screenshots or deploy publicly."
    )
    records = local_records()
else:
    st.info(
        "SYNTHETIC DEMONSTRATION — fictional buildings, probabilities, context and dollars. "
        "These are not observations or model results for real properties."
    )
    records = demo_records()


def choose_building():
    event = st.selectbox("Event", ["Eaton", "Palisades"])
    available = [row for row in records if row["event"] == event]
    chosen = st.selectbox("Building", [row["id"] for row in available])
    return next(row for row in available if row["id"] == chosen)


if page == "Project overview":
    st.subheader("Evidence first. Every uncertain building stays visible.")
    st.caption(
        "Counts below describe the immutable Phase 2 QC snapshot, not the fictional map examples."
    )
    columns = st.columns(4)
    for column, label, value in zip(
        columns,
        ["QC records", "Accepted QC", "Awaiting review", "Real training examples"],
        [157, 11, 146, 0],
        strict=True,
    ):
        column.metric(label, value)
    st.write(
        "The verified pilot connects pre/post imagery, footprints, official inspection labels, "
        "structure type and NASA fire context. All 11 accepted QC examples are Eaton "
        "residences labeled destroyed. Palisades has no fully accepted examples."
    )
    st.write(
        "Scientific model accuracy, calibrated confidence and actual structural loss "
        "have not been established. Software training checks use generated shapes only."
    )
    st.dataframe(
        pd.DataFrame(
            {
                "Event": ["Eaton", "Palisades"],
                "Records": [50, 107],
                "Accepted": [11, 0],
                "Review": [39, 107],
            }
        ),
        hide_index=True,
    )
elif page == "Event map":
    st.subheader("Explore the review inventory")
    event = st.selectbox("Event", ["Eaton", "Palisades"])
    available = [row for row in records if row["event"] == event]
    types = st.multiselect(
        "Structure types",
        sorted({r["structure_type"] for r in available}),
        default=sorted({r["structure_type"] for r in available}),
    )
    minimum = st.slider("Minimum uncalibrated demo probability", 0.0, 1.0, 0.0, disabled=local)
    review_only = st.checkbox("Show only records requiring review", value=True)
    selected = [
        r
        for r in available
        if r["structure_type"] in types
        and (r["confidence"] is None or r["confidence"] >= minimum)
        and (not review_only or local or r["prediction"]["human_review_required"])
    ]
    st.metric("Buildings shown", len(selected))
    if local:
        st.caption(
            "Map shows available footprint centroids. Missing-footprint records remain "
            "in the table. No real building has a trained model prediction."
        )
    if not local:
        st.caption(
            "Fictional points placed near event centers for interface testing. "
            "They do not identify real inspected buildings."
        )
    points = pd.DataFrame(
        [
            {k: row[k] for k in ("id", "latitude", "longitude", "damage")}
            for row in selected
            if row["latitude"] is not None
        ]
    )
    if not points.empty:
        colors = [[100, 180, 120], [230, 205, 90], [245, 165, 65], [235, 105, 60], [190, 55, 65]]
        points["color"] = [
            colors[CLASSES.index(value)] if value in CLASSES else [140, 150, 160]
            for value in points["damage"]
        ]
        layer = pdk.Layer(
            "ScatterplotLayer",
            points,
            get_position="[longitude, latitude]",
            get_fill_color="color",
            get_radius=35,
            pickable=True,
        )
        st.pydeck_chart(
            pdk.Deck(
                layers=[layer],
                map_style=None,
                initial_view_state=pdk.ViewState(
                    latitude=points.latitude.mean(), longitude=points.longitude.mean(), zoom=14
                ),
                tooltip={"text": "{id}\n{damage}"},
            )
        )
        st.caption("Offline point layer: no private coordinates are sent to a basemap service.")
    st.dataframe(
        pd.DataFrame(
            [{k: r[k] for k in ("id", "structure_type", "damage", "confidence")} for r in selected]
        ),
        hide_index=True,
    )
elif page == "Building inspection":
    row = choose_building()
    st.subheader(row["id"])
    st.write("Structure type:", row["structure_type"])
    if local:
        import numpy as np
        import rasterio
        from PIL import Image

        source = row["local_row"]
        root = ROOT / "data/processed/emberestimate-pilot-v0.1"
        images = []
        for field in ("pre_image_path", "post_image_path"):
            with rasterio.open(root / source[field]) as image:
                images.append(np.moveaxis(image.read([1, 2, 3]), 0, -1))
        images.append(Image.open(root / source["mask_path"]))
        for column, image, caption in zip(
            st.columns(3),
            images,
            ["Pre-fire · local only", "Post-fire · local only", "Source footprint mask"],
            strict=True,
        ):
            column.image(image, caption=caption)
        st.write("No trained model prediction or calibrated confidence exists for this building.")
        st.table(
            pd.DataFrame(
                {
                    "Quality check": [
                        "Alignment",
                        "Residual (meters)",
                        "Footprint association",
                        "QC status",
                    ],
                    "Result": [
                        source["alignment_status"],
                        str(source["alignment_error_m"]),
                        source["association_status"],
                        source["review_status"],
                    ],
                }
            )
        )
        st.write(
            "Review flags:",
            ", ".join(reason.replace("_", " ") for reason in source["quality_flags"])
            or "No blocking QC flags",
        )
        st.caption(
            "NASA radar context is nominally 40 m and does not classify this individual building."
        )
        auxiliary = source["nasa_auxiliary_features"]
        st.write(
            "Radar-change context fraction within 60 m:",
            auxiliary.get("nasa_radar_change_fraction_60m"),
        )
        st.write("Valid radar center pixel:", "Yes" if auxiliary.get("nasa_valid_pixel") else "No")
        st.write("Estimated structural loss: not available; no validated prediction or cost basis.")
        with st.expander("Source provenance and permissions"):
            st.write("Radar product:", source["nasa_product"])
            st.write("Radar source date:", source["nasa_source_date"])
            st.write("Source permissions:", source["data_license_status"])
            st.write(
                "Pre-fire source/date:", source["pre_image_source"], source["pre_capture_date"]
            )
            st.write(
                "Post-fire source/date:", source["post_image_source"], source["post_capture_date"]
            )
        if os.getenv("EMBER_SHOW_LOCAL_LABELS") == "1":
            st.write("Official label · local only:", source["damage_label_original"])
        else:
            st.caption(
                "Official label display disabled while downstream permissions are unresolved."
            )
    else:
        for column, image, caption in zip(
            st.columns(3),
            demo_images(row["id"]),
            ["Fictional pre image", "Fictional post image", "Fictional mask"],
            strict=True,
        ):
            column.image(image, caption=caption)
        st.write("Illustrative class:", row["damage"])
        st.caption(
            "Official inspection label: not applicable to a fictional building. "
            "Alignment and footprint geometry are generated test inputs."
        )
        st.bar_chart(
            pd.DataFrame(
                {
                    "Class": CLASSES,
                    "Fictional probability": row["prediction"]["class_probabilities"],
                }
            ).set_index("Class")
        )
        st.write(
            "Calibrated confidence: not available. NASA context: no real product used in demo."
        )
        assumptions = json.loads((ROOT / "configs/loss/illustrative.json").read_text())
        scenario = estimate_loss(
            row["prediction"]["class_probabilities"],
            assumptions["cost_lower_central_upper_usd"],
            assumptions["ratio_lower"],
            assumptions["ratio_central"],
            assumptions["ratio_upper"],
            building_id=row["id"],
        )
        st.write(
            f"Hypothetical structural-loss scenario: ${scenario['expected_loss']:,.0f}; "
            f"range ${scenario['lower_estimate']:,.0f}–${scenario['upper_estimate']:,.0f}."
        )
        st.caption(
            "Illustrative arithmetic using fictional probabilities and costs; "
            "not a real loss estimate."
        )
        st.write(
            "Review reasons:",
            ", ".join(
                reason.replace("_", " ") for reason in row["prediction"]["human_review_reasons"]
            ),
        )
        st.caption(
            "Provenance: generated geometric shapes and analyst-selected probabilities; "
            "synthetic-app-v1, no trained assessment model."
        )
elif page == "Model performance":
    st.subheader("Scientific results: not yet measured")
    st.write(
        "No eligible real classifier training or test set is available. No Eaton or "
        "Palisades accuracy is reported. Tiny generated-data runs verify software only."
    )
    st.table(
        pd.DataFrame(
            {
                "Measure": ["LA macro F1", "Severe-damage recall", "Calibration"],
                "Status": ["Not yet measured"] * 3,
            }
        )
    )
elif page == "Efficiency results":
    st.subheader("Measured architecture cost")
    st.caption(
        "Random-weight architecture benchmarks on generated inputs measure speed and "
        "memory. They do not measure predictive quality."
    )
    path = ROOT / "reports/efficiency/benchmark.csv"
    if path.exists():
        table = pd.read_csv(path)
        st.dataframe(
            table[
                [
                    "backbone",
                    "mode",
                    "image_size",
                    "batch_size",
                    "precision",
                    "latency_median_ms",
                    "buildings_per_second",
                    "peak_allocated_bytes",
                ]
            ],
            hide_index=True,
        )
    else:
        st.info("Engineering benchmark has not been run in this checkout.")
elif page == "Loss-estimation assumptions":
    st.subheader("Illustrative structural-loss sensitivity")
    st.warning(
        "Hypothetical costs and damage ratios. No actual LA loss estimate or insurance payout."
    )
    assumptions = json.loads((ROOT / "configs/loss/illustrative.json").read_text())
    st.dataframe(
        pd.DataFrame(
            {
                "Class": CLASSES,
                "Lower": assumptions["ratio_lower"],
                "Central": assumptions["ratio_central"],
                "Upper": assumptions["ratio_upper"],
            }
        ),
        hide_index=True,
    )
    central = st.number_input("Hypothetical replacement cost (USD)", min_value=0.0, value=500000.0)
    radius = st.slider("Probability sensitivity radius", 0.0, 0.5, 0.1)
    p = [0.1, 0.1, 0.1, 0.2, 0.5]
    result = estimate_loss(
        p,
        [central * 0.6, central, central * 1.6],
        assumptions["ratio_lower"],
        assumptions["ratio_central"],
        assumptions["ratio_upper"],
        probability_radius=radius,
    )
    st.write("Fictional probability vector:", p)
    st.metric("Illustrative expected structural loss", f"${result['expected_loss']:,.0f}")
    st.write(f"Scenario range: ${result['lower_estimate']:,.0f}–${result['upper_estimate']:,.0f}")
    st.caption(
        "Scenario envelope, not a confidence interval. Excludes land, contents, business "
        "interruption and insurance terms. Damage percentages are not monetary ratios."
    )
    aggregate = aggregate_losses([result])
    st.write(
        "Illustrative subtotal covers",
        aggregate["included"],
        "fictional building;",
        aggregate["missing_cost"],
        "excluded for missing costs.",
    )
elif page == "Data sources and licenses":
    st.subheader("Source-specific rights stay attached to the data")
    st.table(
        pd.DataFrame(
            {
                "Source": ["Maxar", "DINS", "NOAA / NAIP", "NASA radar", "xBD"],
                "Current status": [
                    "Noncommercial; weights unresolved",
                    "Unresolved",
                    "Permissive source imagery; joins separate",
                    "Downstream unresolved",
                    "Registration; CC BY-NC-SA; weights unresolved",
                ],
            }
        )
    )
    st.markdown(
        "[Official xBD registration](https://xview2.org/signup) · "
        "[NOAA imagery](https://storms.ngs.noaa.gov/) · "
        "[NASA data policy](https://www.earthdata.nasa.gov/engage/open-data-services-software/data-use-policy)"
    )
    st.write(
        "The public demonstration uses only generated shapes. No DINS photos, owner "
        "names, addresses or restricted crops are bundled with the application."
    )
else:
    st.subheader("Human review is required")
    st.write(WARNING)
    st.write(
        "Prohibited uses: automatic insurance denial, final claim settlement, final "
        "engineering decisions, owner profiling, deployment outside evaluated geography "
        "without validation, and treating no visible damage as proof of no damage."
    )
    st.write(
        "Overhead images can miss interior damage. Timing, shadows, trees, registration, "
        "footprint identity and unequal class/structure coverage can change conclusions."
    )
