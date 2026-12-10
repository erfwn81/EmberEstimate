"""Fetch the public, account-free inputs of every registry fire (protocol revisions 4 and 7).

Writes data/active_fire/multi/<fire>/raw/ (git-ignored). Steps, in order, each idempotent:
  dins        CAL FIRE DINS statewide share, this incident only, 3 fields (no addresses)
  footprints  USA Structures in the DINS extent + 600 m (same query as Palisades/Eaton)
  terrain     USGS 3DEP 1/3 arc-second DEM, resampled to 10 m UTM 11N
  landfire    FBFM40 from the last LANDFIRE release before the fire
  goes        GOES-16/17/18 FDC CONUS, discovery - 1 h to discovery + 40 h (files another
              fire already holds are hard-linked, not downloaded again)
  viirs       VIIRS I-band active fires (2024+ fires only; the archive starts 2024-02)
  hrrr        HRRR 10 m wind and gust, even-hour runs, leads 3/5/7 h, cropped on arrival

Every byte fetched is added to data/active_fire/multi/download_ledger.json; the script stops
before a step if the ledger passes BUDGET (the project's 10 GB rule, with headroom).
Palisades and Eaton reuse the inputs already on disk and are skipped.
"""

import argparse
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import numpy as np

from emberestimate.active_fire import sources
from emberestimate.active_fire.fires import MULTI, REGISTRY, fire_dir, inputs

BUDGET = 9.5e9
LEDGER = MULTI / "download_ledger.json"
DINS_LAYER = ("https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/"
              "POSTFIRE_MASTER_DATA_SHARE/FeatureServer/0")
DINS_FIELDS = ["OBJECTID", "DAMAGE", "STRUCTURETYPE"]  # no address, APN or owner fields
USA_LAYER = ("https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
             "USA_Structures_View/FeatureServer/0")
USA_FIELDS = ["OBJECTID", "BUILD_ID", "OCC_CLS", "PRIM_OCC", "HEIGHT", "SQMETERS"]
DEM_TILE = ("/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/"
            "current/{name}/USGS_13_{name}.tif")
LANDFIRE = ("https://lfps.usgs.gov/arcgis/rest/services/Landfire_{v}/{v}_FBFM40_CONUS/"
            "ImageServer/exportImage")
HRRR_FIELDS = ["UGRD:10 m above ground", "VGRD:10 m above ground", "GUST:surface"]
HRRR_LEADS = (3, 5, 7)
GOES_BEFORE, GOES_AFTER = timedelta(hours=1), timedelta(hours=40)
VIIRS_WINDOWS = ((7, 30, 12, 0), (18, 30, 23, 0))  # night and day passes over SoCal (UTC)
DETECTION_PAD_M = 20_000
WIND_PAD_M = 25_000


# --------------------------------------------------------------------------- bookkeeping
def ledger() -> dict:
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"total_bytes": 0,
                                                                   "entries": []}


def charge(fire: str, step: str, nbytes: int):
    book = ledger()
    book["total_bytes"] += int(nbytes)
    book["entries"].append({"fire": fire, "step": step, "bytes": int(nbytes),
                            "at_utc": datetime.now(UTC).isoformat()})
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(book, indent=1) + "\n")


def guard():
    total = ledger()["total_bytes"]
    if total > BUDGET:
        raise SystemExit(f"Download ledger at {total / 1e9:.2f} GB > budget; stopping.")


def manifest(fire: str, step: str, payload: dict):
    path = fire_dir(fire) / "raw" / f"manifest_{step}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"retrieved_at_utc": datetime.now(UTC).isoformat()} | payload
    path.write_text(json.dumps(payload, indent=1, default=str) + "\n")
    print(fire, step, {k: v for k, v in payload.items() if not isinstance(v, list | dict)},
          flush=True)


def dins_points(fire: str) -> np.ndarray:
    features = json.loads(inputs(fire)["dins"].read_text())["features"]
    return np.array([f["geometry"]["coordinates"][:2] for f in features], float)


def utm_bounds(fire: str, pad: float):
    points = dins_points(fire)
    (x0, y0), (x1, y1) = points.min(0) - pad, points.max(0) + pad
    return float(x0), float(y0), float(x1), float(y1)


def lonlat_box(fire: str, pad: float):
    from rasterio.warp import transform_bounds

    return transform_bounds("EPSG:32611", "EPSG:4326", *utm_bounds(fire, pad))


# --------------------------------------------------------------------------- steps
def fetch_dins(fire: str):
    from emberestimate.arcgis import page_features

    path = inputs(fire)["dins"]
    if path.exists():
        return
    params = {"where": f"INCIDENTNUM='{REGISTRY[fire].dins_incident}'", "outSR": "32611"}
    result = page_features(DINS_LAYER, params, DINS_FIELDS, page_size=2000)
    collection = {"type": "FeatureCollection",
                  "crs": {"type": "name",
                          "properties": {"name": "urn:ogc:def:crs:EPSG::32611"}},
                  "features": [{"type": "Feature", "properties": row["attributes"],
                                "geometry": {"type": "Point", "coordinates": [
                                    row["geometry"]["x"], row["geometry"]["y"]]}}
                               for row in result["features"] if row.get("geometry")]}
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(collection)
    path.write_text(text)
    charge(fire, "dins", len(text))
    manifest(fire, "dins", {"layer": DINS_LAYER, "query": params, "fields": DINS_FIELDS,
                            "features": len(collection["features"]),
                            "license_status": "DINS reuse terms unconfirmed; local only"})


def fetch_footprints(fire: str):
    from emberestimate.arcgis import page_features

    path = inputs(fire)["footprints"]
    if path.exists():
        return
    x0, y0, x1, y1 = utm_bounds(fire, 600)
    envelope = {"xmin": x0, "ymin": y0, "xmax": x1, "ymax": y1,
                "spatialReference": {"wkid": 32611}}
    params = {"where": "STATE_FIPS='06'", "geometryType": "esriGeometryEnvelope",
              "geometry": json.dumps(envelope), "inSR": "32611",
              "spatialRel": "esriSpatialRelIntersects", "outSR": "32611"}
    result = page_features(USA_LAYER, params, USA_FIELDS, page_size=2000)
    text = json.dumps(result)
    path.write_text(text)
    charge(fire, "footprints", len(text))
    manifest(fire, "footprints", {"layer": USA_LAYER, "query": params,
                                  "features": result["count"]})


def dem_tiles(box_lonlat) -> list[str]:
    west, south, east, north = box_lonlat
    return [f"n{lat:02d}w{lon:03d}" for lat in range(math.ceil(south), math.ceil(north) + 1)
            for lon in range(math.ceil(-east), math.ceil(-west) + 1)]


def fetch_terrain(fire: str):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject

    path = inputs(fire)["dem"]
    if path.exists():
        return
    x0, y0, x1, y1 = utm_bounds(fire, 1500)
    width, height = int((x1 - x0) / 10), int((y1 - y0) / 10)
    transform = from_origin(x0, y1, 10, 10)
    target = np.full((height, width), np.nan, np.float32)
    tiles = dem_tiles(lonlat_box(fire, 1500))
    used = []
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for name in tiles:
            try:
                with rasterio.open(DEM_TILE.format(name=name)) as src:
                    reproject(rasterio.band(src, 1), target, dst_transform=transform,
                              dst_crs="EPSG:32611", resampling=Resampling.bilinear,
                              dst_nodata=np.nan, init_dest_nodata=False)
                used.append(name)
            except rasterio.errors.RasterioIOError:
                continue  # ocean or Mexico: no tile
    with rasterio.open(path, "w", driver="GTiff", width=width, height=height, count=1,
                       dtype="float32", crs="EPSG:32611", transform=transform, nodata=np.nan,
                       compress="deflate") as dst:
        dst.write(target, 1)
    charge(fire, "terrain", path.stat().st_size * 4)  # window reads, rough upper bound
    manifest(fire, "terrain", {"tiles": used, "grid": [width, height, 10],
                               "bounds": [x0, y0, x1, y1],
                               "nan_fraction": float(np.isnan(target).mean())})


def fetch_landfire(fire: str):
    from emberestimate.provenance import download_small

    path = inputs(fire)["fuel"]
    if path.exists():
        return
    version = REGISTRY[fire].landfire
    x0, y0, x1, y1 = utm_bounds(fire, 1500)
    params = {"bbox": f"{x0},{y0},{x1},{y1}", "bboxSR": "32611", "imageSR": "32611",
              "size": f"{int((x1 - x0) / 30)},{int((y1 - y0) / 30)}", "format": "tiff",
              "interpolation": "RSP_NearestNeighbor", "f": "image"}
    url = f"{LANDFIRE.format(v=version)}?{urlencode(params)}"
    for attempt in range(5):
        try:
            report = download_small(url, path)
            break
        except OSError:  # the image service drops long exports now and then
            if attempt == 4:
                raise
            time.sleep(10 * (attempt + 1))
    charge(fire, "landfire", report["bytes"])
    manifest(fire, "landfire", {"release": version, "bytes": report["bytes"],
                                "query": params})


def fetch_goes(fire: str):
    info = REGISTRY[fire]
    bucket = f"noaa-goes{info.goes}"
    start, end = info.discovered - GOES_BEFORE, info.discovered + GOES_AFTER
    keys = sources.goes_keys(start, end, bucket=bucket)
    out = inputs(fire)["goes"]
    out.mkdir(parents=True, exist_ok=True)
    # FDC CONUS files cover all of California: a file another fire already holds (Camp and
    # Woolsey share 8-10 November 2018) is hard-linked instead of downloaded again.
    held = {p.name: p for other in REGISTRY if other != fire
            for p in (inputs(other)["goes"].glob("*.nc") if inputs(other)["goes"].exists()
                      else [])}
    linked = 0
    for item in keys:
        name = item["key"].rsplit("/", 1)[1]
        if name in held and not (out / name).exists():
            (out / name).hardlink_to(held[name])
            linked += 1

    def one(item):
        name = item["key"].rsplit("/", 1)[1]
        return sources.download(sources.object_url(bucket, item["key"]), out / name)

    with ThreadPoolExecutor(8) as pool:
        fetched = sum(pool.map(one, keys))
    charge(fire, "goes", fetched)
    manifest(fire, "goes", {"bucket": bucket, "files": len(keys), "files_linked": linked,
                            "bytes_listed": sum(k["size"] for k in keys),
                            "bytes_fetched_now": fetched, "window_utc": [start, end]})


def fetch_viirs(fire: str):
    info = REGISTRY[fire]
    if not info.viirs:
        manifest(fire, "viirs", {"granules": 0, "reason": "before the 2024-02 archive start"})
        return
    box = lonlat_box(fire, DETECTION_PAD_M)
    start, end = info.discovered - timedelta(hours=10), info.discovered + GOES_AFTER
    days = sorted({(start + timedelta(hours=h)).date() for h in
                   range(int((end - start).total_seconds() // 3600) + 1)})
    candidates = []
    for satellite, bucket in sources.VIIRS_BUCKETS.items():
        for day in days:
            for item in sources.s3_list(bucket, f"VIIRS_EFIRE_VIIRSI_EDR/{day:%Y/%m/%d}/"):
                t = sources.file_times(item["key"], calendar=True)["start"]
                in_pass = any(t.replace(hour=h0, minute=m0) <= t <= t.replace(hour=h1, minute=m1)
                              for h0, m0, h1, m1 in VIIRS_WINDOWS)
                if in_pass and start <= t <= end:
                    candidates.append((satellite, bucket, item))

    def check(entry):
        _, bucket, item = entry
        polygon = sources.viirs_bounds(sources.object_url(bucket, item["key"]))
        return entry if sources.polygon_intersects_box(polygon, box) else None

    with ThreadPoolExecutor(8) as pool:
        matches = [m for m in pool.map(check, candidates) if m]
    out, kept, fetched = inputs(fire)["viirs"], [], 0
    for satellite, bucket, item in matches:
        name = item["key"].rsplit("/", 1)[1]
        fetched += sources.download(sources.object_url(bucket, item["key"]), out / name)
        kept.append({"satellite": satellite, "key": item["key"], "size": item["size"]})
    out.mkdir(parents=True, exist_ok=True)
    charge(fire, "viirs", fetched + 32768 * len(candidates))
    manifest(fire, "viirs", {"candidates_header_checked": len(candidates),
                             "granules": len(kept), "bytes": sum(k["size"] for k in kept),
                             "box_lonlat": box, "files": kept})


def crop_grib(payload: bytes, box):
    from rasterio.io import MemoryFile
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    with MemoryFile(payload) as memory, memory.open() as source:
        bounds = transform_bounds("EPSG:4326", source.crs, *box)
        window = from_bounds(*bounds, transform=source.transform).round_offsets().round_lengths()
        window = window.intersection(from_bounds(*source.bounds, transform=source.transform))
        data = source.read(1, window=window, boundless=False).astype(np.float32)
        return data, source.window_transform(window), source.crs.to_wkt()


def hrrr_inits(discovered: datetime) -> list[datetime]:
    first = (discovered - timedelta(hours=3)).replace(minute=0, second=0, microsecond=0)
    first -= timedelta(hours=first.hour % 2)
    last = discovered + timedelta(hours=38)
    inits, t = [], first
    while t <= last:
        inits.append(t)
        t += timedelta(hours=2)
    return inits


def fetch_hrrr(fire: str):
    out = inputs(fire)["hrrr"]
    out.mkdir(parents=True, exist_ok=True)
    box = lonlat_box(fire, WIND_PAD_M)
    jobs = [(init, lead) for init in hrrr_inits(REGISTRY[fire].discovered)
            for lead in HRRR_LEADS]

    def one(job):
        init, lead = job
        path = out / f"hrrr_{init:%Y%m%d%H}_f{lead:02d}.npz"
        if path.exists():
            return 0
        arrays, size, transform, wkt = {}, 0, None, None
        for message in sources.hrrr_messages(init, lead, HRRR_FIELDS):
            payload = sources.fetch_message(message)
            size += len(payload)
            data, transform, wkt = crop_grib(payload, box)
            arrays[message["label"].split(":")[0].lower()] = data
        np.savez_compressed(path, **arrays, transform=np.array(transform)[:6],
                            crs_wkt=np.array(wkt), init=np.array(init.isoformat()),
                            lead_hours=np.array(lead))
        return size

    with ThreadPoolExecutor(6) as pool:
        fetched = sum(pool.map(one, jobs))
    charge(fire, "hrrr", fetched)
    manifest(fire, "hrrr", {"bucket": sources.HRRR_BUCKET, "runs": len(jobs) // 3,
                            "leads": HRRR_LEADS, "fields": HRRR_FIELDS, "box_lonlat": box,
                            "bytes_fetched_now": fetched})


STEPS = {"dins": fetch_dins, "footprints": fetch_footprints, "terrain": fetch_terrain,
         "landfire": fetch_landfire, "goes": fetch_goes, "viirs": fetch_viirs,
         "hrrr": fetch_hrrr}


def main(fires: list[str], steps: list[str]):
    for fire in fires:
        if REGISTRY[fire].shared_inputs or REGISTRY[fire].role == "excluded":
            continue
        for step in steps:
            guard()
            done = fire_dir(fire) / "raw" / f"manifest_{step}.json"
            if done.exists() and step in ("goes", "viirs", "hrrr"):
                continue
            STEPS[step](fire)
    print(f"ledger total {ledger()['total_bytes'] / 1e9:.2f} GB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fires", nargs="*", default=list(REGISTRY))
    parser.add_argument("--steps", nargs="*", default=list(STEPS), choices=list(STEPS))
    arguments = parser.parse_args()
    main(arguments.fires, arguments.steps)
