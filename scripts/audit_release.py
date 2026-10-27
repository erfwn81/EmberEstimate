"""Audit tracked/publishable candidates without printing suspected secrets or deleting files."""

import argparse
import json
import re
import subprocess
from pathlib import Path

FORBIDDEN = {
    ".tif",
    ".tiff",
    ".jp2",
    ".gpkg",
    ".parquet",
    ".pt",
    ".pth",
    ".ckpt",
    ".onnx",
    ".zip",
    ".png",
    ".jpg",
    ".jpeg",
}
SECRET_PATTERNS = {
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def audit(root):
    root = Path(root).resolve()
    listed = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root
    ).split(b"\0")
    findings, size, files = [], 0, sorted({p.decode() for p in listed if p})
    for name in files:
        path = root / name
        if not path.resolve().is_relative_to(root):
            findings.append({"file": name, "kind": "symlink_outside_project"})
            continue
        if not path.is_file():
            continue
        size += path.stat().st_size
        if path.suffix.lower() in FORBIDDEN or (
            name.startswith(("data/", "outputs/")) and path.name != "README.md"
        ):
            findings.append({"file": name, "kind": "data_or_binary_artifact_review_required"})
        if path.stat().st_size > 5_000_000:
            findings.append({"file": name, "kind": "oversized_file_review_required"})
            continue
        try:
            content = path.read_text()
        except UnicodeError:
            continue
        for kind, expression in SECRET_PATTERNS.items():
            if expression.search(content):
                findings.append({"file": name, "kind": kind})
    return {
        "files_scanned": len(files),
        "bytes_scanned": size,
        "findings": findings,
        "notes": [
            "Candidate paths and common credential signatures checked; no files deleted.",
            "Manual privacy/source review remains required; regex is not a legal audit.",
            "Ignored data/checkpoints/screenshots are not publication candidates.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/release/audit.json"))
    args = parser.parse_args()
    result = audit(Path.cwd())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if result["findings"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
