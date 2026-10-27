"""Acquire bounded public metadata and address-free records for the proposed Eaton pilot.

No imagery is downloaded. Records stay in ignored data/; retrieval is not redistribution permission.
"""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

from emberestimate.discovery import fetch_metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/pilot_metadata"))
    parser.add_argument("--resume", action="store_true",
                        help="Reuse hash-verified existing metadata")
    args = parser.parse_args()
    envelope = {"xmin": -118.129, "ymin": 34.191, "xmax": -118.1265, "ymax": 34.1935,
                "spatialReference": {"wkid": 4326}}
    common = {"f": "json", "where": "1=1", "geometry": json.dumps(envelope),
              "geometryType": "esriGeometryEnvelope", "inSR": "4326",
              "spatialRel": "esriSpatialRelIntersects", "returnGeometry": "true",
              "outSR": "32611", "resultRecordCount": 200}
    dins = ("https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/"
            "DINS_2025_Eaton_Public_View/FeatureServer/0/query?")
    usa = ("https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
           "USA_Structures_View/FeatureServer/0/query?")
    maxar = ("https://maxar-opendata.s3.amazonaws.com/events/"
             "WildFires-LosAngeles-Jan-2025/ard/11/031311103033/")
    urls = {
        "dins_eaton_pilot": dins + urlencode(common | {
            "outFields": "OBJECTID,DAMAGE,STRUCTURETYPE"}),
        "usa_pilot": usa + urlencode(common | {
            "where": "STATE_FIPS = '06'",
            "outFields": "OBJECTID,BUILD_ID,OCC_CLS,PRIM_OCC,SQMETERS,IMAGE_DATE"}),
        "maxar_pre_full": maxar + "2025-01-01/10400100A17E8600.json",
        "maxar_post_full": maxar + "2025-01-10/1050010040277300.json",
    }
    for name, url in urls.items():
        destination = args.output / f"{name}.json"
        if destination.exists():
            if not args.resume:
                raise FileExistsError(f"Choose a fresh output directory: {destination}")
            sidecar = destination.with_name(destination.name + ".provenance.json")
            prior = json.loads(sidecar.read_text())
            if prior["requested_url"] != url or prior["sha256"] != hashlib.sha256(
                destination.read_bytes()
            ).hexdigest():
                raise ValueError(f"Provenance mismatch: {destination}")
            print(f"{name}: reused verified snapshot")
            continue
        provenance = fetch_metadata(url, destination)
        print(f"{name}: {provenance['bytes']} bytes")


if __name__ == "__main__":
    main()
