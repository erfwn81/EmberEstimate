"""End-to-end `emberestimate predict` throughput on one dense Palisades block (local data).

Runs the full pipeline (raster windowing/resampling, coarse alignment, histogram matching,
crops, model) on the block's NAIP pre and Maxar post GeoTIFFs and its footprints, on the GPU
(PyTorch) and on the CPU (PyTorch and ONNX Runtime). Writes
reports/experiments/phase3_predict_benchmark.json.
"""

import argparse
import json
from argparse import Namespace
from collections import Counter
from pathlib import Path

from shapely import from_wkt
from shapely.geometry import mapping

from ember_estimate.inference import run

DATASET = Path("data/phase3/emberestimate-palisades-v0.3")
BLOCKS = Path("data/phase3/palisades/blocks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("outputs/release/final_model"))
    parser.add_argument("--work", type=Path, default=Path("outputs/phase3/predict_benchmark"))
    args = parser.parse_args()
    records = json.loads((DATASET / "uniform_naip/records.json").read_text())
    with_post = {p.stem for p in (BLOCKS / "maxar_post").glob("*.tif")}
    block = Counter(r["block"] for r in records if r["block"] in with_post).most_common(1)[0][0]
    chosen = [r for r in records if r["block"] == block]
    args.work.mkdir(parents=True, exist_ok=True)
    footprints = args.work / f"{block}_footprints.geojson"
    footprints.write_text(json.dumps({
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32611"}},
        "features": [{"type": "Feature", "id": r["record_id"],
                      "properties": {"structure_type": r["structure_type_original"],
                                     "footprint_source": r["footprint_source"],
                                     "assoc_status": r["assoc_status"]},
                      "geometry": mapping(from_wkt(r["footprint_wkt"]))} for r in chosen]}))
    results = {"block": block, "buildings": len(chosen)}
    for name, backend, device in [("gpu_torch", "torch", "cuda"), ("cpu_torch", "torch", "cpu"),
                                  ("cpu_onnx", "onnx", "cpu")]:
        summary = run(Namespace(footprints=footprints, bbox=None,
                                pre=str(BLOCKS / "naip_pre" / f"{block}.tif"),
                                post=str(BLOCKS / "maxar_post" / f"{block}.tif"),
                                model=args.model, backend=backend, device=device,
                                batch_size=64, output=args.work / f"{block}_{name}.geojson"))
        timing = json.loads((args.work / f"{block}_{name}.geojson").read_text())[
            "properties"]["timing"]
        results[name] = timing | summary
        print(name, summary, flush=True)
    Path("reports/experiments/phase3_predict_benchmark.json").write_text(
        json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
