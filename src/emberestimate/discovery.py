"""Bounded, metadata-only HTTP retrieval with an auditable provenance sidecar."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

MAX_METADATA_BYTES = 2_000_000


def fetch_metadata(url: str, destination: Path, limit: int = MAX_METADATA_BYTES) -> dict:
    if urlsplit(url).scheme != "https":
        raise ValueError("Metadata URLs must use HTTPS")
    if not 0 < limit <= MAX_METADATA_BYTES:
        raise ValueError("Metadata limit must be between 1 and 2,000,000 bytes")
    sidecar = destination.with_name(destination.name + ".provenance.json")
    if destination.exists() or sidecar.exists():
        raise FileExistsError("Choose a new destination to preserve previous evidence")
    request = Request(url, headers={"User-Agent": "EmberEstimate/0.1 metadata feasibility"})
    with urlopen(request, timeout=45) as response:
        if urlsplit(response.url).scheme != "https":
            raise ValueError("Refusing a non-HTTPS final URL")
        length = response.headers.get("Content-Length")
        if length and int(length) > limit:
            raise ValueError("Response exceeds metadata byte limit")
        payload = response.read(limit + 1)
        if len(payload) > limit:
            raise ValueError("Response exceeds metadata byte limit")
        content_type = response.headers.get_content_type()
        if content_type not in {"application/json", "text/json", "text/plain", "text/xml",
                                "application/xml", "application/geo+json"}:
            raise ValueError(f"Expected metadata, received {content_type}")
        # ArcGIS sometimes returns service errors with HTTP status 200.
        if "json" in content_type:
            decoded = json.loads(payload)
            if isinstance(decoded, dict) and "error" in decoded:
                raise ValueError(f"Remote service error: {decoded['error']}")
        provenance = {
            "requested_url": url, "resolved_url": response.url,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(),
            "content_type": content_type,
            "license_status": "Not inferred; consult source-specific terms",
        }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)
    sidecar.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    return provenance
