"""Immutable local snapshots and bounded exports with content hashes."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1_048_576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_snapshot(path: Path):
    provenance = json.loads(path.with_name(path.name + ".provenance.json").read_text())
    if sha256(path) != provenance["sha256"]:
        raise ValueError(f"Snapshot hash mismatch: {path}")
    return json.loads(path.read_text())


def download_small(url: str, path: Path, limit: int = 20_000_000) -> dict:
    """Only for specified small exports/flight metadata, never a bulk imagery downloader."""
    if not url.startswith("https://") or not 0 < limit <= 20_000_000:
        raise ValueError("HTTPS and a maximum 20 MB export budget required")
    sidecar = path.with_name(path.name + ".provenance.json")
    if path.exists():
        prior = json.loads(sidecar.read_text())
        if prior["requested_url"] != url or prior["sha256"] != sha256(path):
            raise ValueError(f"Existing export provenance mismatch: {path}")
        return prior
    if sidecar.exists():
        raise FileExistsError(sidecar)
    with urlopen(Request(url, headers={"User-Agent": "EmberEstimate/0.2 research"}),
                 timeout=60) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Non-HTTPS redirect")
        if int(response.headers.get("Content-Length", 0)) > limit:
            raise ValueError("Export exceeds byte budget")
        payload = response.read(limit + 1)
        if len(payload) > limit:
            raise ValueError("Export exceeds byte budget")
        if payload.lstrip().startswith((b'{"error"', b"<html", b"<!DOCTYPE html")):
            raise ValueError("Service error returned instead of export")
        report = {"requested_url": url, "resolved_url": response.url,
                  "retrieved_at_utc": datetime.now(UTC).isoformat(), "bytes": len(payload),
                  "sha256": hashlib.sha256(payload).hexdigest(),
                  "content_type": response.headers.get_content_type()}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    sidecar.write_text(json.dumps(report, indent=2) + "\n")
    return report
