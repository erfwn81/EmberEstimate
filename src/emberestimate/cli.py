"""Command-line entry points: environment report, metadata fetch and research inference."""

import argparse
import json
from pathlib import Path

from emberestimate.discovery import fetch_metadata
from emberestimate.hardware import hardware_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="EmberEstimate research feasibility tools")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Read-only hardware and environment report")
    metadata = sub.add_parser("metadata", help="Fetch at most 2 MB of public metadata")
    metadata.add_argument("url")
    metadata.add_argument("destination", type=Path)
    predict = sub.add_parser("predict", help="Building damage inference (research use only)")
    where = predict.add_mutually_exclusive_group(required=True)
    where.add_argument("--footprints", type=Path, help="footprint polygons GeoJSON")
    where.add_argument("--bbox", type=float, nargs=4, metavar=("W", "S", "E", "N"),
                       help="lon/lat bbox; footprints from ORNL/FEMA USA Structures")
    predict.add_argument("--pre", required=True, help="pre-fire raster path or https URL")
    predict.add_argument("--post", required=True, help="post-fire raster path or https URL")
    predict.add_argument("--model", type=Path, default=Path("outputs/release/final_model"))
    predict.add_argument("--backend", choices=["torch", "onnx"], default="torch")
    predict.add_argument("--device", choices=["cuda", "cpu"])
    predict.add_argument("--batch-size", type=int, default=64)
    predict.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "predict":
        from ember_estimate.inference import run  # heavy optional dependencies

        try:
            print(json.dumps(run(args), indent=2))
        except (OSError, ValueError) as exc:
            parser.exit(1, f"{exc}\n")
        return 0
    try:
        result = hardware_report() if args.command == "doctor" else fetch_metadata(
            args.url, args.destination
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, indent=2))
    return 0
