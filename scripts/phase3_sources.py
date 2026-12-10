"""Phase 3 acquisition (Palisades or Eaton): all DINS records, footprints, imagery and blocks.

Steps run in order and are individually resumable:
  dins, footprints, stac, naip, associate, plan, imagery, summary
Imagery is read as fixed UTM blocks through the metered Phase 3 range cache (10 GB cap).
"""

import argparse
import collections
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

import numpy as np
from shapely import STRtree
from shapely.geometry import Point, box, shape
from shapely.ops import unary_union

from emberestimate.arcgis import fetch_json, page_features
from emberestimate.association import associate
from emberestimate.provenance import download_small, sha256

ROOT = Path("data/phase3/palisades")
CACHE = Path("data/phase3/range-cache")
DINS = ("https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/"
        "DINS_2025_Palisades_Public_View/FeatureServer/0")
USA = ("https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
       "USA_Structures_View/FeatureServer/0")
NAIP = "https://apps.geo.fpac.usda.gov/geo-imagery/rest/services/naip/conus_naip/ImageServer"
MS_BUILDINGS = ("https://minedbuildings.z5.web.core.windows.net/global-buildings/2026-02-03/"
                "global-buildings.geojsonl/RegionName=UnitedStates/quadkey=023012311/"
                "part-00015-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz")
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Transportation/MapServer"
STAC = "https://maxar-opendata.s3.amazonaws.com/events/WildFires-LosAngeles-Jan-2025/collection.json"
EVENT_START = "2025-01-07"
DINS_FIELDS = ["OBJECTID", "DAMAGE", "STRUCTURETYPE"]
# No PROP_ADDR/PROP_CITY/PROP_ZIP/LONGITUDE/LATITUDE/UUID: identity and address fields stay out.
USA_FIELDS = ["OBJECTID", "BUILD_ID", "OCC_CLS", "PRIM_OCC", "HEIGHT", "SQMETERS",
              "IMAGE_DATE", "SOURCE"]
# Approved pairing (user decision, 2026-11-04): see docs/DECISIONS.md D021.
MAXAR_PRE = "10400100A17B5900"
MAXAR_POST = "10400100A0B73800"
MAXAR_POST_FILL = "105001004042BF00"
NAIP_VINTAGE = "20240506"
MS_TILES = [("023012311", None)]  # set by configure()
MS_BASE = ("https://minedbuildings.z5.web.core.windows.net/global-buildings/2026-02-03/"
           "global-buildings.geojsonl/RegionName=UnitedStates/")
# Per-event settings. Eaton catalogs are chosen from its coverage table (D026).
EVENTS = {
    "palisades": {"root": "data/phase3/palisades", "dins_layer": "DINS_2025_Palisades_Public_View",
                  "maxar_pre": "10400100A17B5900", "maxar_post": "10400100A0B73800",
                  "maxar_post_fill": "105001004042BF00", "naip_vintage": "20240506",
                  "ms_tiles": [("023012311", MS_BUILDINGS)]},
    "eaton": {"root": "data/phase3/eaton", "dins_layer": "DINS_2025_Eaton_Public_View",
              # D026: from the Eaton coverage table, label-free, mirroring Palisades D021.
              "maxar_pre": "10400100A17E8600", "maxar_post": "10400100A07CE400",
              "maxar_post_fill": "1050010040277300",
              "naip_vintage": "2024", "ms_tiles": [
                  ("023012311", MS_BUILDINGS),
                  ("023013200", MS_BASE + "quadkey=023013200/"
                                "part-00111-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz")]},
    # Protocol revision 5: labels and footprints only (no imagery steps). The Microsoft
    # footprint host is not reachable from the build environment, so ms_tiles is empty and
    # the fallback step records that no fallback was applied.
    "park": {"root": "data/phase3/park", "dins_layer": "DINS_2024_Park_Public_View",
             "maxar_pre": None, "maxar_post": None, "maxar_post_fill": None,
             "naip_vintage": "2024", "ms_tiles": [], "event_date": "2024-07-24",
             # Revision 5 amendment 1: footprints traced after the ignition are dropped.
             "footprints_before": "2024-07-24T21:52:43+00:00"},
}
EVENT_DATE = "2025-01-07"
FOOTPRINTS_BEFORE = None


def configure(event):
    """Point the module-level settings at one event (default: Palisades, as before)."""
    global ROOT, DINS, MAXAR_PRE, MAXAR_POST, MAXAR_POST_FILL, NAIP_VINTAGE, MS_TILES
    global EVENT_DATE, FOOTPRINTS_BEFORE
    settings = EVENTS[event]
    EVENT_DATE = settings.get("event_date", "2025-01-07")
    FOOTPRINTS_BEFORE = settings.get("footprints_before")
    ROOT = Path(settings["root"])
    DINS = ("https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/"
            f"{settings['dins_layer']}/FeatureServer/0")
    MAXAR_PRE, MAXAR_POST = settings["maxar_pre"], settings["maxar_post"]
    MAXAR_POST_FILL, NAIP_VINTAGE = settings["maxar_post_fill"], settings["naip_vintage"]
    MS_TILES = settings["ms_tiles"]
POSTING = 0.30517578125  # Maxar ARD visual posting (m); blocks are aligned to it.
BLOCK = 3072 * POSTING  # 937.5 m block core
MARGIN = 256 * POSTING  # 78.125 m overlap so a lean-corrected crop never crosses a block edge
CROP_HALF_M = 40.0  # half-width of the largest planned crop plus lean/registration allowance
DESTROYED = "Destroyed (>50%)"


def provenance(path: Path, report: dict):
    report = report | {"retrieved_at_utc": datetime.now(UTC).isoformat(),
                       "bytes": path.stat().st_size, "sha256": sha256(path)}
    path.with_name(path.name + ".provenance.json").write_text(json.dumps(report, indent=2) + "\n")


def load(path: Path):
    sidecar = json.loads(path.with_name(path.name + ".provenance.json").read_text())
    if sha256(path) != sidecar["sha256"]:
        raise ValueError(f"Hash mismatch: {path}")
    return json.loads(path.read_text())


def step_dins():
    path = ROOT / "dins_all.geojson"
    if path.exists():
        return
    params = {"outSR": "32611"}
    result = page_features(DINS, params, DINS_FIELDS, page_size=2000)
    collection = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32611"}},
        "features": [{"type": "Feature", "properties": row["attributes"],
                      "geometry": {"type": "Point",
                                   "coordinates": [row["geometry"]["x"], row["geometry"]["y"]]}}
                     for row in result["features"]]}
    ROOT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(collection))
    provenance(path, {"layer": DINS, "query": params | {"where": "1=1"},
                      "fields_kept": DINS_FIELDS, "fields_dropped": ["GLOBALID"],
                      "service_count": result["count"], "features": len(result["features"]),
                      "pages": result["pages"], "page_size": 2000,
                      "license_status": "DINS derivative/training rights unresolved; local only"})
    print("DINS", len(result["features"]), "of", result["count"])


def dins_labels():
    collection = load(ROOT / "dins_all.geojson")
    return [{"attributes": f["properties"],
             "geometry": {"x": f["geometry"]["coordinates"][0],
                          "y": f["geometry"]["coordinates"][1]}}
            for f in collection["features"]]


def dins_bounds(labels, pad=0.0):
    xs = [row["geometry"]["x"] for row in labels]
    ys = [row["geometry"]["y"] for row in labels]
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def step_footprints():
    path = ROOT / "footprints_usa.json"
    if path.exists():
        return
    bounds = dins_bounds(dins_labels(), pad=100)
    envelope = dict(zip(["xmin", "ymin", "xmax", "ymax"], bounds, strict=True))
    params = {"where": "STATE_FIPS='06'", "geometryType": "esriGeometryEnvelope",
              "geometry": json.dumps(envelope | {"spatialReference": {"wkid": 32611}}),
              "inSR": "32611", "spatialRel": "esriSpatialRelIntersects", "outSR": "32611"}
    result = page_features(USA, params, USA_FIELDS, page_size=2000)
    features, dropped = result["features"], 0
    if FOOTPRINTS_BEFORE:
        features, dropped = drop_post_event(features, FOOTPRINTS_BEFORE)
    path.write_text(json.dumps({"spatialReference": {"wkid": 32611}, "features": features}))
    provenance(path, {"layer": USA, "query": params, "fields_kept": USA_FIELDS,
                      "service_count": result["count"], "features": len(features),
                      "pages": result["pages"], "page_size": 2000,
                      "image_date_before": FOOTPRINTS_BEFORE,
                      "dropped_post_event_or_undated": dropped})
    print("Footprints", len(features), "of", result["count"], "dropped", dropped)


def drop_post_event(features, before: str):
    """Keep footprints traced from imagery dated before ``before`` (ISO time, UTC)."""
    cutoff = datetime.fromisoformat(before).timestamp() * 1000
    kept = [f for f in features if f["attributes"].get("IMAGE_DATE") is not None
            and f["attributes"]["IMAGE_DATE"] < cutoff]
    return kept, len(features) - len(kept)


def stac_items():
    root = fetch_json(STAC)
    items = []
    for link in root["links"]:
        if link["rel"] != "child":
            continue
        url = urljoin(STAC, link["href"])
        collection = fetch_json(url)
        for item_link in collection["links"]:
            if item_link["rel"] == "item":
                item_url = urljoin(url, item_link["href"])
                items.append({"url": item_url, "item": fetch_json(item_url)})
    return items


def step_stac():
    path = ROOT / "maxar_items.json"
    labels = dins_labels()
    if not path.exists():
        lonlat = fetch_json(f"{DINS}/query?" + urlencode(
            {"f": "json", "where": "1=1", "returnExtentOnly": "true", "outSR": "4326"}))["extent"]
        west, south, east, north = lonlat["xmin"], lonlat["ymin"], lonlat["xmax"], lonlat["ymax"]
        selected = [entry for entry in stac_items()
                    if not (entry["item"]["bbox"][2] < west or entry["item"]["bbox"][0] > east
                            or entry["item"]["bbox"][3] < south
                            or entry["item"]["bbox"][1] > north)]
        path.write_text(json.dumps({"collection": STAC, "dins_extent_lonlat": lonlat,
                                    "items": selected}))
        provenance(path, {"collection": STAC, "selection": "item bbox intersects DINS extent",
                          "items": len(selected), "license": "CC-BY-NC-4.0"})
    items = load(path)["items"]
    points = [Point(r["geometry"]["x"], r["geometry"]["y"]) for r in labels]
    damage = [r["attributes"]["DAMAGE"] for r in labels]
    tree = STRtree(points)
    by_catalog = collections.defaultdict(list)
    for entry in items:
        by_catalog[entry["item"]["properties"]["catalog_id"]].append(entry["item"])
    rows = []
    for catalog, members in sorted(by_catalog.items()):
        props = members[0]["properties"]
        footprint = unary_union([shape(m["properties"]["proj:geometry"]) for m in members])
        covered = tree.query(footprint, predicate="intersects")
        rows.append({"catalog_id": catalog, "datetime": props["datetime"],
                     "phase": "pre" if props["datetime"][:10] < EVENT_START else "post",
                     "platform": props["platform"], "gsd": props["gsd"],
                     "off_nadir_mean": round(float(np.mean(
                         [m["properties"]["view:off_nadir"] for m in members])), 1),
                     "view_azimuth": props["view:azimuth"],
                     "max_tile_cloud_percent": max(m["properties"].get("tile:clouds_percent", 0)
                                                   for m in members),
                     "tiles": len(members), "dins_covered": len(covered),
                     "dins_covered_percent": round(100 * len(covered) / len(points), 2),
                     "destroyed_covered": sum(damage[i] == DESTROYED for i in covered)})
    (ROOT / "maxar_coverage.json").write_text(json.dumps(rows, indent=2) + "\n")
    for row in sorted(rows, key=lambda r: r["datetime"]):
        print(row["phase"], row["catalog_id"], row["datetime"], row["platform"],
              row["dins_covered"], row["destroyed_covered"])


def step_naip():
    path = ROOT / "naip_catalog.json"
    if path.exists():
        catalog = load(path)
    else:
        bounds = dins_bounds(dins_labels(), pad=200)
        envelope = dict(zip(["xmin", "ymin", "xmax", "ymax"], bounds, strict=True))
        url = f"{NAIP}/query?" + urlencode({
            "f": "json", "where": "1=1", "returnGeometry": "true", "outSR": "32611",
            "geometry": json.dumps(envelope | {"spatialReference": {"wkid": 32611}}),
            "geometryType": "esriGeometryEnvelope", "inSR": "32611",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "OBJECTID,Name,Category,QQNAME,QQDATE,iDate_ts"})
        catalog = fetch_json(url)
        path.write_text(json.dumps(catalog))
        provenance(path, {"requested_url": url, "service": NAIP})
    vintages = collections.Counter()
    for feature in catalog["features"]:
        name = feature["attributes"]["Name"]
        if name.startswith("m_"):
            vintages[(name.rsplit("_", 1)[-1], name.split("_")[4])] += 1
    print("NAIP quarter-quads by (date, posting cm):", dict(vintages))
    latest = max(vintages)[0]
    # NAIP_VINTAGE is a date prefix: "20240506" (Palisades, one flight date) or "2024"
    # (Eaton, quarter-quads flown on 6 and 8 May 2024). Every pre raster must be pre-fire.
    if not NAIP_VINTAGE or not latest.startswith(NAIP_VINTAGE) or latest >= "20250107":
        raise ValueError(f"Latest NAIP vintage {latest} differs from planned {NAIP_VINTAGE}")
    return sorted(f["attributes"]["OBJECTID"] for f in catalog["features"]
                  if f["attributes"]["Name"].rsplit("_", 1)[-1].startswith(NAIP_VINTAGE))


def step_associate():
    path = ROOT / "association.json"
    if path.exists():
        return
    labels = dins_labels()
    footprints = load(ROOT / "footprints_usa.json")["features"]
    records, polygons, invalid = associate(labels, footprints, event_date=EVENT_DATE,
                                           near_m=10.0)
    for row in records:
        index = row["footprint_index"]
        row["footprint_objectid"] = (footprints[index]["attributes"]["OBJECTID"]
                                     if index is not None else None)
        row["candidate_footprint_objectids"] = [
            footprints[i]["attributes"]["OBJECTID"] for i in row["candidate_footprint_indices"]]
    path.write_text(json.dumps({"near_m": 10.0, "footprint_source": "ORNL/FEMA USA Structures",
                                "invalid_footprints": {str(k): v for k, v in invalid.items()},
                                "records": records}))
    provenance(path, {"inputs": ["dins_all.geojson", "footprints_usa.json"],
                      "method": "emberestimate.association.associate(near_m=10.0)"})


def metered_download(url: str, path: Path, limit: int) -> dict:
    """Stream one explicitly budgeted object to disk, verifying length and recording a hash."""
    import hashlib

    if path.exists():
        return json.loads(path.with_name(path.name + ".provenance.json").read_text())
    with urlopen(Request(url, headers={"User-Agent": "EmberEstimate/0.2 research"}),
                 timeout=120) as response:
        expected = int(response.headers["Content-Length"])
        if expected > limit:
            raise ValueError(f"{url} is {expected:,} bytes, over the {limit:,} budget")
        digest, written = hashlib.sha256(), 0
        partial = path.with_suffix(path.suffix + ".partial")
        path.parent.mkdir(parents=True, exist_ok=True)
        with partial.open("wb") as stream:
            for chunk in iter(lambda: response.read(1_048_576), b""):
                stream.write(chunk)
                digest.update(chunk)
                written += len(chunk)
    if written != expected:
        raise ValueError("Truncated download")
    partial.rename(path)
    report = {"requested_url": url, "bytes": written, "sha256": digest.hexdigest(),
              "retrieved_at_utc": datetime.now(UTC).isoformat()}
    path.with_name(path.name + ".provenance.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def step_msfootprints():
    """Microsoft ML footprints, used only for DINS points with no ORNL/FEMA match."""
    import gzip

    from rasterio.warp import transform_geom

    path = ROOT / "footprints_ms.json"
    if path.exists():
        return
    from rasterio.warp import transform_bounds

    raws = []
    for quadkey, url in MS_TILES:
        raw = Path(f"data/phase3/sources/ms_buildings_{quadkey}.csv.gz")
        metered_download(url, raw, limit=200_000_000)
        raws.append(raw)
    labels = dins_labels()
    left, bottom, right, top = dins_bounds(labels, pad=100)
    area = box(left, bottom, right, top)
    west, south, east, north = transform_bounds("EPSG:32611", "EPSG:4326", left, bottom,
                                                right, top, densify_pts=21)
    features = []
    for raw in raws:
        with gzip.open(raw, "rt") as stream:
            for line in stream:
                feature = json.loads(line)
                ring = feature["geometry"]["coordinates"][0]
                lon, lat = ring[0]
                # Cheap lon/lat prefilter (DINS extent plus margin) before reprojecting.
                if not (west - 0.01 < lon < east + 0.01 and south - 0.01 < lat < north + 0.01):
                    continue
                geometry = transform_geom("EPSG:4326", "EPSG:32611", feature["geometry"])
                if not shape(geometry).intersects(area):
                    continue
                properties = feature["properties"]
                features.append({"attributes": {"OBJECTID": len(features) + 1,
                                                "MS_HEIGHT": properties.get("height"),
                                                "MS_CONFIDENCE": properties.get("confidence"),
                                                "IMAGE_DATE": None},
                                 "geometry": {"rings": geometry["coordinates"]}})
    path.write_text(json.dumps({"spatialReference": {"wkid": 32611}, "features": features}))
    provenance(path, {"source": [url for _, url in MS_TILES], "release": "2026-02-03",
                      "quadkeys": [quadkey for quadkey, _ in MS_TILES],
                      "imagery_vintage": "not provided per feature; may postdate the fire",
                      "license": "ODbL", "features": len(features)})
    print("Microsoft footprints in DINS extent:", len(features))


def step_fallback():
    """Associate ORNL-unmatched DINS points against Microsoft footprints (same rules)."""
    path = ROOT / "association.json"
    data = load(path)
    if data.get("fallback_applied"):
        return
    if not MS_TILES:
        for row in data["records"]:
            row.setdefault("footprint_source", "ornl_fema_usa_structures")
        data["fallback_applied"] = True
        data["fallback_recovered"] = 0
        data["fallback_skipped"] = "no Microsoft footprint tiles configured for this event"
        path.write_text(json.dumps(data))
        provenance(path, {"inputs": ["dins_all.geojson", "footprints_usa.json"],
                          "method": "associate(near_m=10.0); no Microsoft fallback"})
        print("Fallback skipped: no Microsoft footprint tiles")
        return
    labels = dins_labels()
    footprints = load(ROOT / "footprints_ms.json")["features"]
    missing = [i for i, row in enumerate(data["records"]) if row["association_method"] == "none"]
    records, _, _ = associate([labels[i] for i in missing], footprints, near_m=10.0)
    recovered = 0
    for index, row in zip(missing, records, strict=True):
        original = data["records"][index]
        original["footprint_source"] = "ornl_fema_usa_structures"
        if row["association_method"] == "none":
            continue
        recovered += 1
        row["footprint_source"] = "microsoft_ml_2026_02_03"
        row["footprint_objectid"] = (footprints[row["footprint_index"]]["attributes"]["OBJECTID"]
                                     if row["footprint_index"] is not None else None)
        row["candidate_footprint_objectids"] = [
            footprints[i]["attributes"]["OBJECTID"] for i in row["candidate_footprint_indices"]]
        # Fallback geometry is never a clean match: vintage unknown, different producer.
        row["review_reason"].append("fallback_footprint_source")
        if row["association_status"] == "matched":
            row["association_status"] = "review"
        data["records"][index] = row
    for row in data["records"]:
        row.setdefault("footprint_source", "ornl_fema_usa_structures")
    data["fallback_applied"] = True
    data["fallback_recovered"] = recovered
    path.write_text(json.dumps(data))
    provenance(path, {"inputs": ["dins_all.geojson", "footprints_usa.json",
                                 "footprints_ms.json"],
                      "method": "associate(near_m=10.0); Microsoft fallback for unmatched only"})
    print(f"Fallback recovered {recovered} of {len(missing)} unmatched points")


def step_roads():
    """Census TIGER road centerlines: label-independent registration reference corridors."""
    path = ROOT / "roads_tiger.json"
    if path.exists():
        return
    bounds = dins_bounds(dins_labels(), pad=100)
    envelope = dict(zip(["xmin", "ymin", "xmax", "ymax"], bounds, strict=True))
    params = {"geometryType": "esriGeometryEnvelope",
              "geometry": json.dumps(envelope | {"spatialReference": {"wkid": 32611}}),
              "inSR": "32611", "spatialRel": "esriSpatialRelIntersects", "outSR": "32611"}
    features, counts = [], {}
    for layer in (6, 8):  # secondary roads (72k scale) and local roads; no primary roads here
        # Street names are not needed and are dropped.
        result = page_features(f"{TIGER}/{layer}", params, ["OBJECTID", "MTFCC"], 2000)
        counts[layer] = result["count"]
        for row in result["features"]:
            row["attributes"]["layer"] = layer
        features += result["features"]
    path.write_text(json.dumps({"spatialReference": {"wkid": 32611}, "features": features}))
    provenance(path, {"service": TIGER, "layers": counts, "query": params,
                      "fields_kept": ["OBJECTID", "MTFCC"], "license": "public domain (US Census)"})
    print("TIGER road segments:", counts)


def block_bounds(column, row):
    left, bottom = column * BLOCK, row * BLOCK
    return (left - MARGIN, bottom - MARGIN, left + BLOCK + MARGIN, bottom + BLOCK + MARGIN)


def catalog_footprints(catalog):
    items = [e for e in load(ROOT / "maxar_items.json")["items"]
             if e["item"]["properties"]["catalog_id"] == catalog]
    return items, unary_union([shape(e["item"]["properties"]["proj:geometry"]) for e in items])


def step_plan():
    labels = dins_labels()
    _, pre = catalog_footprints(MAXAR_PRE)
    _, post = catalog_footprints(MAXAR_POST)
    _, fill = catalog_footprints(MAXAR_POST_FILL)
    blocks = collections.defaultdict(lambda: {"buildings": [], "pre": False, "fill": False,
                                              "post": False})
    assignment = {}
    for row in labels:
        x, y = row["geometry"]["x"], row["geometry"]["y"]
        key = (math.floor(x / BLOCK), math.floor(y / BLOCK))
        crop = Point(x, y).buffer(CROP_HALF_M)
        block = blocks[key]
        block["buildings"].append(row["attributes"]["OBJECTID"])
        in_post = post.contains(crop)
        block["post"] |= post.intersects(crop)
        # D023a: GE01 blocks wherever GE01 covers a crop (ge01_post ablation), not only gaps.
        block["fill"] |= fill.intersects(crop)
        block["fill_needed_for_main"] = block.get("fill_needed_for_main", False) or (
            not in_post and fill.intersects(crop))
        block["pre"] |= pre.intersects(crop)
        assignment[row["attributes"]["OBJECTID"]] = {
            "block": f"{key[0]}_{key[1]}", "maxar_pre_full": pre.contains(crop),
            "maxar_post_full": in_post, "maxar_fill_full": fill.contains(crop)}
    estimates = {}
    for catalog, flag in [(MAXAR_PRE, "pre"), (MAXAR_POST, "post"), (MAXAR_POST_FILL, "fill")]:
        items, _ = catalog_footprints(catalog)
        needed = unary_union([box(*block_bounds(*k)) for k, b in blocks.items() if b[flag]])
        total = 0
        for entry in items:
            area = shape(entry["item"]["properties"]["proj:geometry"])
            href = urljoin(entry["url"], entry["item"]["assets"]["visual"]["href"])
            with urlopen(Request(href, method="HEAD"), timeout=60) as response:
                size = int(response.headers["Content-Length"])
            # Upper bound: the needed share of each tile's data area, at full COG density.
            fraction = area.intersection(needed).area / area.area if area.area else 0
            total += fraction * size
        estimates[catalog] = total
    naip_blocks = len(blocks)
    naip_bytes = naip_blocks * 1823 * 1823 * 3  # uncompressed upper bound per exported block
    plan = {"block_m": BLOCK, "margin_m": MARGIN, "posting_m": POSTING,
            "blocks": {f"{k[0]}_{k[1]}": v for k, v in sorted(blocks.items())},
            "buildings": assignment, "estimated_bytes": estimates | {"naip": naip_bytes}}
    (ROOT / "block_plan.json").write_text(json.dumps(plan))
    for name, value in plan["estimated_bytes"].items():
        print(f"  estimated {name}: {value / 1e9:.3f} GB")
    print(f"  estimated total: {sum(plan['estimated_bytes'].values()) / 1e9:.3f} GB")
    print(f"{len(blocks)} blocks; pre {sum(b['pre'] for b in blocks.values())}, "
          f"post {sum(b['post'] for b in blocks.values())}, "
          f"fill {sum(b['fill'] for b in blocks.values())}")
    return plan


def visual_assets(catalog):
    items, _ = catalog_footprints(catalog)
    return [(entry, urljoin(entry["url"], entry["item"]["assets"]["visual"]["href"]))
            for entry in items]


def read_maxar_block(proxy, cache, members, bounds):
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.windows import Window

    width = height = round((bounds[2] - bounds[0]) / POSTING)
    data = np.zeros((3, height, width), np.uint8)
    valid = np.zeros((height, width), bool)
    for entry, url in members:
        item_box = box(*entry["item"]["properties"]["proj:bbox"])
        if not item_box.intersects(box(*bounds)):
            continue
        key = cache.register(url)
        with rasterio.open(f"{proxy}/{key}.tif") as source:
            if abs(source.transform.a - POSTING) > 1e-9 or str(source.crs) != "EPSG:32611":
                raise ValueError(f"Unexpected Maxar grid for {url}")
            col = (bounds[0] - source.transform.c) / POSTING
            row = (source.transform.f - bounds[3]) / POSTING
            if abs(col - round(col)) > 1e-6 or abs(row - round(row)) > 1e-6:
                raise ValueError("Block is not aligned to the Maxar posting")
            col, row = round(col), round(row)
            window = Window(col, row, width, height).intersection(
                Window(0, 0, source.width, source.height))
            pixels = source.read([1, 2, 3], window=window)
            mask = source.dataset_mask(window=window) > 0
        top, left = window.row_off - row, window.col_off - col
        target = (slice(top, top + window.height), slice(left, left + window.width))
        # First valid source wins; tiles of one acquisition do not overlap in valid data.
        fill = mask & ~valid[target]
        for band in range(3):
            data[band][target][fill] = pixels[band][fill]
        valid[target] |= fill
    return data, valid, from_origin(bounds[0], bounds[3], POSTING, POSTING)


def naip_block(name, naip_ids):
    """Export one block of locked 2024 NAIP at native ~0.6 m (USDA ImageServer)."""
    path = ROOT / "blocks" / "naip_pre" / f"{name}.tif"
    if path.exists():
        return
    bounds = block_bounds(*map(int, name.split("_")))
    size = round((bounds[2] - bounds[0]) / 0.6)
    parameters = {
        "bbox": ",".join(map(str, bounds)), "bboxSR": "32611", "imageSR": "32611",
        "size": f"{size},{size}", "format": "tiff", "bandIds": "0,1,2",
        "interpolation": "RSP_BilinearInterpolation", "compression": "LZW",
        "mosaicRule": json.dumps({"mosaicMethod": "esriMosaicLockRaster",
                                  "lockRasterIds": naip_ids}), "f": "image"}
    download_small(f"{NAIP}/exportImage?" + urlencode(parameters), path)


def step_naip_blocks(threads=3):
    """NAIP exports are server-bound (~250 kbit/s per connection), so fetch several at once.
    Runs newest-first so it meets the sequential imagery step from the other end."""
    from concurrent.futures import ThreadPoolExecutor

    plan = json.loads((ROOT / "block_plan.json").read_text())
    naip_ids = step_naip()
    names = sorted(plan["blocks"], reverse=True)
    with ThreadPoolExecutor(threads) as pool:
        for done, _ in enumerate(pool.map(lambda n: naip_block(n, naip_ids), names), 1):
            if done % 10 == 0:
                print(f"NAIP blocks checked {done}/{len(names)}", flush=True)


def step_imagery(limit=None):
    import rasterio

    from emberestimate.network import Phase3RangeCache
    from emberestimate.raster import write_rgb

    plan = json.loads((ROOT / "block_plan.json").read_text())
    naip_ids = step_naip()
    cache = Phase3RangeCache(CACHE)
    sources = [("maxar_pre", MAXAR_PRE, "pre"), ("maxar_post", MAXAR_POST, "post"),
               ("maxar_post_fill", MAXAR_POST_FILL, "fill")]
    members = {name: visual_assets(catalog) for name, catalog, _ in sources}
    blocks = sorted(plan["blocks"].items())[:limit]
    with cache.server() as proxy, rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
            GDAL_HTTP_MULTIRANGE="SERIAL", GDAL_HTTP_TIMEOUT="60", GDAL_HTTP_MAX_RETRY="4",
            GDAL_CACHEMAX=1024,
            # Fewer, larger range requests: the proxy serializes reads, so latency dominates.
            CPL_VSIL_CURL_CHUNK_SIZE=4_194_304, CPL_VSIL_CURL_CACHE_SIZE=268_435_456):
        for done, (name, block) in enumerate(blocks, 1):
            column, row = map(int, name.split("_"))
            bounds = block_bounds(column, row)
            for source, _, flag in sources:
                path = ROOT / "blocks" / source / f"{name}.tif"
                if not block[flag] or path.exists():
                    continue
                data, valid, transform = read_maxar_block(proxy, cache, members[source], bounds)
                write_rgb(path, data, valid, transform)
            naip_block(name, naip_ids)
            # The proxy runs in a forked process, so the shared ledger is the live meter.
            metered = transferred_bytes()["maxar_range_bytes"]
            print(f"block {done}/{len(blocks)} {name}; Maxar range bytes {metered:,}",
                  flush=True)


def transferred_bytes():
    ledger = CACHE / "transfer-ledger.json"
    maxar = json.loads(ledger.read_text())["reserved_network_bytes"] if ledger.exists() else 0
    naip = sum(json.loads(p.read_text())["bytes"]
               for p in (ROOT / "blocks" / "naip_pre").glob("*.provenance.json"))
    metadata = sum(json.loads(p.read_text())["bytes"] for p in ROOT.glob("*.provenance.json"))
    return {"maxar_range_bytes": maxar, "naip_export_bytes": naip, "metadata_bytes": metadata}


def block_valid_fraction(path, x, y, half=CROP_HALF_M):
    import rasterio
    from rasterio.windows import from_bounds

    if not path.exists():
        return 0.0
    with rasterio.open(path) as source:
        window = from_bounds(x - half, y - half, x + half, y + half, transform=source.transform)
        mask = source.dataset_mask(window=window.round_offsets().round_lengths())
    return float(np.mean(mask > 0)) if mask.size else 0.0


def step_summary():
    labels = dins_labels()
    association = load(ROOT / "association.json")["records"]
    plan = json.loads((ROOT / "block_plan.json").read_text())
    rows = []
    for label, link in zip(labels, association, strict=True):
        attributes = label["attributes"]
        x, y = label["geometry"]["x"], label["geometry"]["y"]
        block = plan["buildings"][str(attributes["OBJECTID"])]["block"]
        coverage = {source: block_valid_fraction(ROOT / "blocks" / source / f"{block}.tif", x, y)
                    for source in ("maxar_pre", "maxar_post", "maxar_post_fill", "naip_pre")}
        post_source = ("maxar_wv03_20250115" if coverage["maxar_post"] >= 0.999 else
                       "maxar_ge01_20250116" if coverage["maxar_post_fill"] >= 0.999 else
                       "partial_or_missing")
        rows.append({"OBJECTID": attributes["OBJECTID"], "DAMAGE": attributes["DAMAGE"],
                     "STRUCTURETYPE": attributes["STRUCTURETYPE"], "block": block,
                     "association_status": link["association_status"],
                     "association_method": link["association_method"],
                     "footprint_objectid": link["footprint_objectid"],
                     "review_reason": link["review_reason"],
                     "naip_pre_valid": coverage["naip_pre"],
                     "maxar_pre_valid": coverage["maxar_pre"],
                     "maxar_pre_available": coverage["maxar_pre"] >= 0.999,
                     "pre_source": "naip_20240506",  # uniform-pre main set (D021)
                     "post_source": post_source})
    path = ROOT / "acquisition_index.json"
    path.write_text(json.dumps(rows))
    provenance(path, {"description": "per-building acquisition index; no addresses",
                      "transferred": transferred_bytes()})
    print(json.dumps(transferred_bytes(), indent=2))
    print("association:", collections.Counter(r["association_method"] for r in rows))
    print("post_source:", collections.Counter(r["post_source"] for r in rows))
    print("maxar_pre_available:", collections.Counter(r["maxar_pre_available"] for r in rows))


STEPS = {"dins": step_dins, "footprints": step_footprints, "stac": step_stac, "naip": step_naip,
         "associate": step_associate, "msfootprints": step_msfootprints,
         "fallback": step_fallback, "roads": step_roads,
         "naip_blocks": step_naip_blocks, "plan": step_plan, "imagery": step_imagery,
         "summary": step_summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("steps", nargs="+", choices=list(STEPS))
    parser.add_argument("--limit", type=int, help="imagery: only the first N blocks")
    parser.add_argument("--event", choices=list(EVENTS), default="palisades")
    args = parser.parse_args()
    configure(args.event)
    for step in args.steps:
        if step == "imagery":
            step_imagery(args.limit)
        else:
            STEPS[step]()


if __name__ == "__main__":
    main()
