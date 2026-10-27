"""Configuration-driven training entry point."""

import argparse
from pathlib import Path

import yaml

from .engine import train


def read_config(path):
    path = Path(path)
    config = yaml.safe_load(path.read_text())
    parent = config.pop("extends", None)
    if parent:
        original = read_config(path.parent / parent)
        for key, value in config.items():
            original[key] = original[key] | value if isinstance(value, dict) else value
        return original
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument(
        "--output", type=Path, help="Fresh run directory; existing runs are preserved"
    )
    args = parser.parse_args()
    config = read_config(args.config)
    if args.output:
        config["output"] = str(args.output)
    result = train(config)
    print(result["experiment_kind"], result["gate"], "seconds", round(result["total_seconds"], 3))


if __name__ == "__main__":
    main()
