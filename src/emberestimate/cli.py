"""Phase 0/1 command-line entry points. No training or bulk downloads."""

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
    args = parser.parse_args(argv)
    try:
        result = hardware_report() if args.command == "doctor" else fetch_metadata(
            args.url, args.destination
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, indent=2))
    return 0
