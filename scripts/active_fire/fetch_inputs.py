"""Fetch the public, account-free inputs of the active-fire study into data/active_fire/raw.

Steps (each idempotent, each writes a manifest with URLs, sizes and retrieval time):
  goes        GOES-18 FDCC files, 2025-01-07 18:00 -> 2025-01-09 18:00 UTC (~145 MB)
  viirs       VIIRS I-band active-fire granules over the study area (header-filtered)
  hrrr        HRRR 10 m wind and gust, cropped to the study area on arrival
  footprints  ORNL/FEMA USA Structures, DINS extent + 600 m, both fires
  perimeter   WFIGS final perimeters (context and sanity checks only, never a feature)
  terrain     USGS 3DEP 1/3 arc-second DEM windows, resampled to 10 m UTM 11N
  landfire    LANDFIRE LF2024 FBFM40 at 30 m (wildland fuel distance)
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from emberestimate.active_fire import sources

RAW = Path("data/active_fire/raw")
STUDY_BOX = (-118.72, 33.98, -117.95, 34.30)  # west, south, east, north (both fires)
GOES_WINDOW = (datetime(2025, 1, 7, 18, tzinfo=UTC), datetime(2025, 1, 9, 18, tzinfo=UTC))
VIIRS_DAYS = (datetime(2025, 1, 7, tzinfo=UTC), datetime(2025, 1, 8, tzinfo=UTC),
              datetime(2025, 1, 9, tzinfo=UTC))
VIIRS_WINDOWS = ((8, 0, 11, 30), (19, 30, 22, 30))  # night and day overpasses over LA (UTC)
HRRR_FIELDS = ["UGRD:10 m above ground", "VGRD:10 m above ground", "GUST:surface"]
HRRR_LEADS = (3, 5, 7)
USA_LAYER = ("https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
             "USA_Structures_View/FeatureServer/0")
USA_FIELDS = ["OBJECTID", "BUILD_ID", "OCC_CLS", "PRIM_OCC", "HEIGHT", "SQMETERS"]
WFIGS = ("https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/"
         "WFIGS_Interagency_Perimeters/FeatureServer/0")
DEM = ("/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/"
       "n35w119/USGS_13_n35w119.tif")
LANDFIRE = ("https://lfps.usgs.gov/arcgis/rest/services/Landfire_LF2024/LF2024_FBFM40_CONUS/"
            "ImageServer/exportImage")


def write_manifest(name: str, payload: dict):
    path = RAW / f"{name}_manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"retrieved_at_utc": datetime.now(UTC).isoformat()} | payload
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n")
    print(name, {k: v for k, v in payload.items() if not isinstance(v, list)})


def fetch_goes():
    keys = sources.goes_keys(*GOES_WINDOW)
    out = RAW / "goes18_fdcc"

    def one(item):
        name = item["key"].rsplit("/", 1)[1]
        return sources.download(sources.object_url(sources.GOES_BUCKET, item["key"]), out / name)

    with ThreadPoolExecutor(8) as pool:
        fetched = sum(pool.map(one, keys))
    write_manifest("goes18_fdcc", {"bucket": sources.GOES_BUCKET, "files": len(keys),
                                   "bytes_listed": sum(k["size"] for k in keys),
                                   "bytes_fetched_now": fetched,
                                   "window_utc": GOES_WINDOW,
                                   "keys": [k["key"] for k in keys]})


def fetch_viirs():
    candidates = []
    for satellite, bucket in sources.VIIRS_BUCKETS.items():
        for day in VIIRS_DAYS:
            for item in sources.s3_list(bucket, f"VIIRS_EFIRE_VIIRSI_EDR/{day:%Y/%m/%d}/"):
                start = sources.file_times(item["key"], calendar=True)["start"]
                for h0, m0, h1, m1 in VIIRS_WINDOWS:
                    lo = day.replace(hour=h0, minute=m0)
                    hi = day.replace(hour=h1, minute=m1)
                    if lo <= start <= hi and start >= GOES_WINDOW[0] - timedelta(hours=10):
                        candidates.append((satellite, bucket, item))
    out, kept = RAW / "viirs_efire", []

    def check(entry):
        satellite, bucket, item = entry
        url = sources.object_url(bucket, item["key"])
        polygon = sources.viirs_bounds(url)
        return entry if sources.polygon_intersects_box(polygon, STUDY_BOX) else None

    with ThreadPoolExecutor(8) as pool:
        matches = [m for m in pool.map(check, candidates) if m]
    for satellite, bucket, item in matches:
        name = item["key"].rsplit("/", 1)[1]
        sources.download(sources.object_url(bucket, item["key"]), out / name)
        kept.append({"satellite": satellite, "key": item["key"], "size": item["size"]})
    write_manifest("viirs_efire", {"candidates_header_checked": len(candidates),
                                   "header_bytes_each": 32768, "granules": len(kept),
                                   "bytes": sum(k["size"] for k in kept), "study_box": STUDY_BOX,
                                   "files": kept})


def crop_grib(payload: bytes, box):
    """Crop one GRIB message to the lon/lat box; return array, transform and CRS WKT."""
    from rasterio.io import MemoryFile
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    with MemoryFile(payload) as memory, memory.open() as source:
        bounds = transform_bounds("EPSG:4326", source.crs, *box)
        window = from_bounds(*bounds, transform=source.transform).round_offsets().round_lengths()
        window = window.intersection(
            from_bounds(*source.bounds, transform=source.transform))
        data = source.read(1, window=window, boundless=False).astype(np.float32)
        return data, source.window_transform(window), source.crs.to_wkt(), source.tags(1)


def fetch_hrrr():
    out = RAW / "hrrr"
    out.mkdir(parents=True, exist_ok=True)
    first = datetime(2025, 1, 7, 17, tzinfo=UTC)
    inits = [first + timedelta(hours=h) for h in range(45)]
    jobs = [(init, lead) for init in inits for lead in HRRR_LEADS]

    def one(job):
        init, lead = job
        path = out / f"hrrr_{init:%Y%m%d%H}_f{lead:02d}.npz"
        if path.exists():
            return 0
        messages = sources.hrrr_messages(init, lead, HRRR_FIELDS)
        arrays, size, transform, wkt = {}, 0, None, None
        for message in messages:
            payload = sources.fetch_message(message)
            size += len(payload)
            data, transform, wkt, _ = crop_grib(payload, STUDY_BOX)
            arrays[message["label"].split(":")[0].lower()] = data
        np.savez_compressed(path, **arrays, transform=np.array(transform)[:6],
                            crs_wkt=np.array(wkt), init=np.array(init.isoformat()),
                            lead_hours=np.array(lead))
        return size

    with ThreadPoolExecutor(6) as pool:
        fetched = sum(pool.map(one, jobs))
    write_manifest("hrrr", {"bucket": sources.HRRR_BUCKET, "inits": len(inits),
                            "leads": HRRR_LEADS, "fields": HRRR_FIELDS,
                            "bytes_fetched_now": fetched, "cropped_to": STUDY_BOX})


def fetch_footprints():
    from emberestimate.arcgis import page_features

    for fire in ("palisades", "eaton"):
        points = np.array([f["geometry"]["coordinates"] for f in json.loads(
            Path(f"data/phase3/{fire}/dins_all.geojson").read_text())["features"]])
        (x0, y0), (x1, y1) = points.min(0) - 600, points.max(0) + 600
        envelope = {"xmin": x0, "ymin": y0, "xmax": x1, "ymax": y1,
                    "spatialReference": {"wkid": 32611}}
        params = {"where": "STATE_FIPS='06'", "geometryType": "esriGeometryEnvelope",
                  "geometry": json.dumps(envelope), "inSR": "32611",
                  "spatialRel": "esriSpatialRelIntersects", "outSR": "32611"}
        result = page_features(USA_LAYER, params, USA_FIELDS, page_size=2000)
        path = RAW / f"footprints_usa_{fire}.json"
        path.write_text(json.dumps(result))
        write_manifest(f"footprints_usa_{fire}", {"layer": USA_LAYER, "query": params,
                                                  "features": result["count"]})


def fetch_perimeter():
    from urllib.parse import urlencode

    from emberestimate.arcgis import fetch_json

    params = {"where": "attr_UniqueFireIdentifier IN ('2025-CALFD-000738','2025-CALAC-009087')",
              "outFields": "attr_IncidentName,attr_UniqueFireIdentifier,"
                           "attr_FireDiscoveryDateTime,poly_GISAcres",
              "returnGeometry": "true", "outSR": "32611", "f": "geojson"}
    payload = fetch_json(f"{WFIGS}/query?" + urlencode(params))
    (RAW / "wfigs_final_perimeters.geojson").write_text(json.dumps(payload))
    write_manifest("wfigs_final_perimeters", {"layer": WFIGS, "query": params,
                                              "features": len(payload["features"]),
                                              "use": "context and sanity checks only"})


def fire_bounds(fire: str, pad: float):
    points = np.array([f["geometry"]["coordinates"] for f in json.loads(
        Path(f"data/phase3/{fire}/dins_all.geojson").read_text())["features"]])
    (x0, y0), (x1, y1) = points.min(0) - pad, points.max(0) + pad
    return x0, y0, x1, y1


def fetch_terrain():
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject

    for fire in ("palisades", "eaton"):
        x0, y0, x1, y1 = fire_bounds(fire, 1500)
        width, height = int((x1 - x0) / 10), int((y1 - y0) / 10)
        transform = from_origin(x0, y1, 10, 10)
        target = np.full((height, width), np.nan, np.float32)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(DEM) as src:
            reproject(rasterio.band(src, 1), target, dst_transform=transform,
                      dst_crs="EPSG:32611", resampling=Resampling.bilinear,
                      dst_nodata=np.nan)
        path = RAW / f"dem10m_{fire}.tif"
        with rasterio.open(path, "w", driver="GTiff", width=width, height=height, count=1,
                           dtype="float32", crs="EPSG:32611", transform=transform,
                           nodata=np.nan, compress="deflate") as dst:
            dst.write(target, 1)
        write_manifest(f"dem10m_{fire}", {"source": DEM.removeprefix("/vsicurl/"),
                                          "grid": [width, height, 10], "bounds": [x0, y0, x1, y1],
                                          "nan_fraction": float(np.isnan(target).mean())})


def fetch_landfire():
    from urllib.parse import urlencode

    from emberestimate.provenance import download_small

    for fire in ("palisades", "eaton"):
        x0, y0, x1, y1 = fire_bounds(fire, 1500)
        params = {"bbox": f"{x0},{y0},{x1},{y1}", "bboxSR": "32611", "imageSR": "32611",
                  "size": f"{int((x1 - x0) / 30)},{int((y1 - y0) / 30)}", "format": "tiff",
                  "interpolation": "RSP_NearestNeighbor", "f": "image"}
        report = download_small(f"{LANDFIRE}?{urlencode(params)}",
                                RAW / f"landfire_fbfm40_{fire}.tif")
        print(fire, report["bytes"])


STEPS = {"goes": fetch_goes, "viirs": fetch_viirs, "hrrr": fetch_hrrr,
         "footprints": fetch_footprints, "perimeter": fetch_perimeter,
         "terrain": fetch_terrain, "landfire": fetch_landfire}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("steps", nargs="+", choices=list(STEPS))
    for step in parser.parse_args().steps:
        STEPS[step]()
