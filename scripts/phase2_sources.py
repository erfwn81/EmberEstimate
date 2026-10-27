"""Acquire the bounded, local-only Phase 2 source snapshots and common-grid region rasters."""

import json
import math
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode, urljoin

import rasterio
from rasterio.warp import transform_bounds

from emberestimate.discovery import fetch_metadata
from emberestimate.network import RangeCache
from emberestimate.provenance import download_small, load_snapshot, sha256
from emberestimate.raster import grid, read_grid, write_rgb

ROOT = Path("data/phase2")
SOURCES = ROOT / "sources"
NAIP = "https://apps.geo.fpac.usda.gov/geo-imagery/rest/services/naip/conus_naip/ImageServer"
NASA = ("https://gis.earthdata.nasa.gov/portal/rest/services/"
        "DISASTERS_202501_FIRE_CA/2501_sentinel1_dmg/ImageServer")
MAXAR = "https://maxar-opendata.s3.amazonaws.com/events/WildFires-LosAngeles-Jan-2025/ard/11/"
EVENTS = {
    "eaton": {
        "labels": Path("data/pilot_metadata/dins_eaton_pilot.json"),
        "footprints": Path("data/pilot_metadata/usa_pilot.json"),
        "pre_item": Path("data/pilot_metadata/maxar_pre_full.json"),
        "post_item": Path("data/pilot_metadata/maxar_post_full.json"),
        "resolution": 0.30517578125, "naip_ids": [24385, 24388], "nasa_id": 1,
        "nasa_date": "2025-01-09",
        "noaa_url": ("https://noaa-eri-pds.s3.amazonaws.com/2025_California_Fires/"
                     "20250128a_RGB/20250128aC1180815w341200n.tif"),
    },
    "palisades": {
        "labels": SOURCES / "palisades_central_labels.json",
        "footprints": SOURCES / "palisades_central_footprints.json",
        "pre_item": None, "post_item": SOURCES / "palisades_central_post.json",
        "resolution": 0.6, "naip_ids": [24370], "nasa_id": 2, "nasa_date": "2025-01-13",
        "noaa_url": ("https://noaa-eri-pds.s3.amazonaws.com/2025_California_Fires/"
                     "20250128a_RGB/20250128aC1183215w340300n.tif"),
    },
}


def metadata(name, url):
    path = SOURCES / f"{name}.json"
    if not path.exists():
        fetch_metadata(url, path)
    return load_snapshot(path)


def acquire_metadata():
    # Reproduce missing Phase 1 Eaton snapshots using its existing bounded acquisition command.
    if not EVENTS["eaton"]["labels"].exists():
        subprocess.run([sys.executable, "scripts/discover_pilot.py", "--resume"], check=True)
    metadata("palisades_central_post", MAXAR + "031311102231/2025-01-14/10400100A06B8000.json")
    box = {"xmin": -118.535, "ymin": 34.045, "xmax": -118.531, "ymax": 34.048,
           "spatialReference": {"wkid": 4326}}
    query = {"f": "json", "where": "1=1", "geometry": json.dumps(box),
             "geometryType": "esriGeometryEnvelope", "inSR": "4326",
             "spatialRel": "esriSpatialRelIntersects", "returnGeometry": "true",
             "outSR": "32611", "resultRecordCount": 250, "orderByFields": "OBJECTID"}
    metadata("palisades_central_labels",
             "https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/"
             "DINS_2025_Palisades_Public_View/FeatureServer/0/query?" + urlencode(query | {
                 "outFields": "OBJECTID,DAMAGE,STRUCTURETYPE"}))
    metadata("palisades_central_footprints",
             "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
             "USA_Structures_View/FeatureServer/0/query?" + urlencode(query | {
                 "where": "STATE_FIPS='06'",
                 "outFields": "OBJECTID,BUILD_ID,PRIM_OCC,SQMETERS,IMAGE_DATE"}))
    metadata("nasa_radar_metadata", NASA + "?f=pjson")
    metadata("nasa_catalog", NASA + "/query?" + urlencode({
        "f": "json", "where": "1=1", "outFields": "objectid,name,date",
        "returnGeometry": "true", "outSR": "4326"}))
    for event in ("Eaton", "Palisades"):
        endpoint = ("https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/"
                    f"DINS_2025_{event}_Public_View/FeatureServer/0/query?")
        stats = [{"statisticType": "count", "onStatisticField": "OBJECTID",
                  "outStatisticFieldName": "count"}]
        metadata(event + "_statistics", endpoint + urlencode({
            "f": "json", "where": "1=1", "returnGeometry": "false",
            "outStatistics": json.dumps(stats),
            "groupByFieldsForStatistics": "DAMAGE,STRUCTURETYPE"}))
        metadata(event + "_count", endpoint + urlencode({
            "f": "json", "where": "1=1", "returnGeometry": "false", "returnCountOnly": "true"}))
    for identifier in [24385, 24388, 24370]:
        metadata(f"naip_{identifier}_info", f"{NAIP}/{identifier}/info?f=pjson")


def region_bounds(labels):
    points = [feature["geometry"] for feature in labels["features"]]
    return (min(p["x"] for p in points) - 70, min(p["y"] for p in points) - 70,
            max(p["x"] for p in points) + 70, max(p["y"] for p in points) + 70)


def acquire_regions():
    cache = RangeCache(ROOT / "range-cache")
    with cache.server() as proxy:
        for event, config in EVENTS.items():
            output = ROOT / "regions" / event
            output.mkdir(parents=True, exist_ok=True)
            labels = load_snapshot(config["labels"])
            if labels.get("exceededTransferLimit"):
                raise ValueError("Truncated labels")
            bounds = region_bounds(labels)
            info = {"bounds_utm": bounds, "grid_m": config["resolution"], "sources": {}}
            for phase in ["pre", "post"]:
                path = config[f"{phase}_item"]
                if path is None:
                    continue
                item = load_snapshot(path)
                provenance = json.loads(path.with_name(path.name + ".provenance.json").read_text())
                url = urljoin(provenance["resolved_url"], item["assets"]["visual"]["href"])
                key = cache.register(url)
                destination = output / f"maxar_{phase}.tif"
                if not destination.exists():
                    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                                      GDAL_HTTP_MULTIRANGE="SERIAL",
                                      GDAL_HTTP_TIMEOUT="50"):
                        with rasterio.open(f"{proxy}/{key}.tif") as source:
                            data, valid, transform = read_grid(source, bounds, config["resolution"])
                    write_rgb(destination, data, valid, transform)
                info["sources"][f"maxar_{phase}"] = {
                    "url": url, "capture_date": item["properties"]["datetime"],
                    "sensor_gsd_m": item["properties"]["gsd"],
                    "native_posting_m": item["assets"]["visual"]["proj:transform"][0],
                    "file": str(destination), "sha256": sha256(destination),
                }
                print(event, phase, "Maxar region ready", flush=True)
            # NOAA: use only the explicitly budgeted tile ranges and preserve native header facts.
            key = cache.register(config["noaa_url"])
            destination = output / "noaa_post.tif"
            header = output / "noaa_header.json"
            if not destination.exists():
                with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                                  CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                                  GDAL_HTTP_MULTIRANGE="SERIAL", GDAL_HTTP_TIMEOUT="50"):
                    with rasterio.open(f"{proxy}/{key}.tif") as source:
                        native = {"crs": str(source.crs), "transform": list(source.transform),
                                  "bounds": list(source.bounds), "tags": source.tags(),
                                  "nodata": source.nodata, "bands": source.count}
                        data, valid, transform = read_grid(source, bounds, config["resolution"])
                write_rgb(destination, data, valid, transform)
                header.write_text(json.dumps(native, indent=2) + "\n")
            info["sources"]["noaa_post"] = {"url": config["noaa_url"], "file": str(destination),
                                                "sha256": sha256(destination),
                                                "native": json.loads(header.read_text())}
            print(event, "NOAA region ready; metered bytes", cache.downloaded, flush=True)
            # USDA: lock actual 2024 raster IDs. Never use the unconstrained latest mosaic.
            _, width, height = grid(bounds, 0.6)
            parameters = {"bbox": ",".join(map(str, bounds)), "bboxSR": "32611",
                          "imageSR": "32611", "size": f"{width},{height}", "format": "tiff",
                          "bandIds": "0,1,2", "interpolation": "RSP_BilinearInterpolation",
                          "mosaicRule": json.dumps({"mosaicMethod": "esriMosaicLockRaster",
                                                    "lockRasterIds": config["naip_ids"]}),
                          "f": "image"}
            destination = output / "naip_pre.tif"
            report = download_small(NAIP + "/exportImage?" + urlencode(parameters), destination)
            info["sources"]["naip_pre"] = report | {"raster_ids": config["naip_ids"],
                                                          "native_gsd_m": 0.6,
                                                          "file": str(destination)}
            print(event, "NAIP export ready", flush=True)
            # NASA: native angular posting, exact dated catalog raster, nearest-neighbor values.
            nasa = load_snapshot(SOURCES / "nasa_radar_metadata.json")
            lonlat = transform_bounds("EPSG:32611", "EPSG:4326", *bounds, densify_pts=21)
            dx, dy = nasa["pixelSizeX"], nasa["pixelSizeY"]
            origin = nasa["extent"]
            left = origin["xmin"] + math.floor((lonlat[0] - origin["xmin"]) / dx) * dx
            top = origin["ymax"] - math.floor((origin["ymax"] - lonlat[3]) / dy) * dy
            width = math.ceil((lonlat[2] - left) / dx)
            height = math.ceil((top - lonlat[1]) / dy)
            nasa_bounds = [left, top - height * dy, left + width * dx, top]
            parameters = {"bbox": ",".join(map(str, nasa_bounds)), "bboxSR": "4326",
                          "imageSR": "4326", "size": f"{width},{height}", "format": "tiff",
                          "pixelType": "U8", "noData": "255",
                          "interpolation": "RSP_NearestNeighbor", "f": "image",
                          "mosaicRule": json.dumps({"mosaicMethod": "esriMosaicLockRaster",
                                                    "lockRasterIds": [config["nasa_id"]]})}
            destination = output / "nasa_radar.tif"
            report = download_small(NASA + "/exportImage?" + urlencode(parameters), destination)
            info["sources"]["nasa_radar"] = report | {
                "raster_id": config["nasa_id"], "date": config["nasa_date"],
                "service": NASA, "native_posting_degrees": [dx, dy],
                "nominal_resolution_m": 40, "file": str(destination)}
            (output / "sources.json").write_text(json.dumps(info, indent=2) + "\n")
            print(event, "NASA export ready", flush=True)


if __name__ == "__main__":
    acquire_metadata()
    acquire_regions()
