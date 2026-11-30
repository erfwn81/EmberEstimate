"""Prepare local data for the plain-language Explorer app (app_explorer.py).

Writes to outputs/explorer/ (git-ignored):
  <fire>_houses.parquet         damage-model prediction vs inspector outcome per house
  <fire>_basemap_{pre,post}.jpg satellite background maps (NAIP before, Maxar after), 6 m
  <fire>_basemap.json           map bounds and resolution
  <fire>_region.parquet         every residential home in the region (Phase 4 regional)
  <fire>_forecast.parquet       hour-by-hour fire status and warning rank per home
Inputs: Phase 3 records and predictions, Phase 3 block tiles, Phase 4 outputs.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from shapely import wkt

from emberestimate import explorer

PHASE4 = Path("data/active_fire")
PREDICTIONS = Path("outputs/phase3/predictions")
RESOLUTION = 6.0
PAD = 400.0


def houses_table(name: str, spec: dict) -> pd.DataFrame:
    key = spec["key"]
    records = json.loads((Path(spec["dataset"]) / "uniform_naip/records.json").read_text())
    by_id = {r["record_id"]: r for r in records}
    features = json.loads((PREDICTIONS / f"{key}_uniform_naip_predictions.geojson")
                          .read_text())["features"]
    rows = []
    for feature in features:
        p = feature["properties"]
        record = by_id[p["record_id"]]
        if record.get("footprint_wkt"):
            centre = wkt.loads(record["footprint_wkt"]).centroid
            x, y = centre.x, centre.y
        else:
            x, y = record["inspection_xy_utm"]
        outcome = explorer.plain_outcome(p["dins_damage"])
        verdict, confidence = explorer.model_words(p["p_destroyed"])
        seen, fair = explorer.seen_words(name, p["split"])
        rows.append({
            "record_id": p["record_id"], "objectid": int(record["inspection_source_id"]),
            "x": float(x), "y": float(y), "dins_damage": p["dins_damage"], "outcome": outcome,
            "p_destroyed": float(p["p_destroyed"]),
            "p_damaged": float((p.get("p_3class") or {}).get("damaged", np.nan)),
            "model_destroyed": bool(p["p_destroyed"] >= 0.5), "verdict": verdict,
            "confidence": confidence, "result": explorer.agreement(p["p_destroyed"] >= 0.5,
                                                                   outcome),
            "tier": p["tier"], "split": p["split"], "fair_test": fair, "seen_text": seen,
            "structure_type": p["structure_type"], "flags": ", ".join(p["flags"]),
            "crop_path": str(Path(spec["dataset"]) / record["post_image_path"]),
            "footprint_wkt": record.get("footprint_wkt") or "",
            "pre_date": record.get("pre_capture_date"),
            "post_date": record.get("post_capture_date"),
            "post_source": p["post_source"], "pre_source": p["pre_source"]})
    frame = pd.DataFrame(rows)
    buildings = PHASE4 / f"buildings_regional_{key}.parquet"
    if buildings.exists():
        arrival = pd.read_parquet(buildings, columns=["record_id", "arrival_observed"])
        arrival = arrival.rename(columns={"record_id": "objectid",
                                          "arrival_observed": "arrival_utc"})
        frame = frame.merge(arrival, on="objectid", how="left")
    else:
        frame["arrival_utc"] = pd.NaT
    return frame


def basemaps(name: str, spec: dict, houses: pd.DataFrame):
    x0, y0 = houses["x"].min() - PAD, houses["y"].min() - PAD
    x1, y1 = houses["x"].max() + PAD, houses["y"].max() + PAD
    bounds = (x0, y0, x1, y1)
    blocks = Path(spec["blocks"])
    images = {
        "pre": explorer.TileIndex(blocks / "naip_pre").window(bounds, RESOLUTION),
        "post": explorer.TileIndex(blocks / "maxar_post", blocks / "maxar_post_fill")
        .window(bounds, RESOLUTION)}
    images = {kind: explorer.prettify(image, stretch=(kind == "post"))
              for kind, image in images.items()}
    for kind, image in images.items():
        Image.fromarray(image).save(explorer.OUT / f"{spec['key']}_basemap_{kind}.jpg",
                                    quality=82)
    meta = {"bounds": bounds, "resolution": RESOLUTION, "width": images["pre"].shape[1],
            "height": images["pre"].shape[0]}
    (explorer.OUT / f"{spec['key']}_basemap.json").write_text(json.dumps(meta, indent=2))
    return meta


def forecast_tables(spec: dict):
    key = spec["key"]
    scores_path = PHASE4 / ("oof_regional_palisades.parquet" if key == "palisades"
                            else "test_regional_eaton.parquet")
    if not scores_path.exists():
        print("no Phase 4 outputs for", key)
        return
    region = pd.read_parquet(PHASE4 / f"buildings_regional_{key}.parquet",
                             columns=["record_id", "x", "y", "destroyed", "inspected", "damage"])
    region.to_parquet(explorer.OUT / f"{key}_region.parquet")
    rows = pd.read_parquet(PHASE4 / f"forecast_rows_regional_{key}.parquet",
                           columns=["record_id", "issue", "reached", "d_known_m"])
    scores = pd.read_parquet(scores_path, columns=["record_id", "issue", "SD_hgb",
                                                   "distance_rank"])
    scores["risk_model_pct"] = scores.groupby("issue")["SD_hgb"].rank(pct=True) * 100
    scores["risk_distance_pct"] = scores.groupby("issue")["distance_rank"].rank(pct=True) * 100
    table = rows.merge(scores[["record_id", "issue", "risk_model_pct", "risk_distance_pct"]],
                       on=["record_id", "issue"], how="left")
    table["record_id"] = table["record_id"].astype("int64")
    table["risk_model_pct"] = table["risk_model_pct"].astype("float32")
    table["risk_distance_pct"] = table["risk_distance_pct"].astype("float32")
    table["d_known_m"] = table["d_known_m"].astype("float32")
    table.to_parquet(explorer.OUT / f"{key}_forecast.parquet")


def main():
    explorer.OUT.mkdir(parents=True, exist_ok=True)
    for name, spec in explorer.FIRES.items():
        houses = houses_table(name, spec)
        houses.to_parquet(explorer.OUT / f"{spec['key']}_houses.parquet")
        meta = basemaps(name, spec, houses)
        forecast_tables(spec)
        print(name, len(houses), meta["width"], meta["height"],
              houses["result"].value_counts().to_dict())


if __name__ == "__main__":
    main()
