"""Deterministic, content-addressed pilot manifests; a QC freeze is not training permission."""

import hashlib
import json
from collections import Counter


def canonical_bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def create_manifest(records, *, created_at, source_versions, limitations):
    if not records or len({row["dataset_version"] for row in records}) != 1:
        raise ValueError("Nonempty single-version dataset required")
    ordered = sorted(records, key=lambda row: (row["fire_id"], row["record_id"]))
    record_hash = hashlib.sha256(canonical_bytes(ordered)).hexdigest()
    events = sorted({row["fire_id"] for row in ordered})
    payload = {
        "dataset_version": ordered[0]["dataset_version"], "schema_version": "1.0.0",
        "creation_date": created_at, "source_versions": source_versions, "events": events,
        "record_count": len(ordered), "records_sha256": record_hash,
        "class_distribution": dict(sorted(Counter(
            row["damage_label_normalized"] for row in ordered).items())),
        "structure_type_distribution": dict(sorted(Counter(
            row["structure_type_normalized"] for row in ordered).items())),
        "accepted_count": sum(row["review_status"] == "accepted" for row in ordered),
        "review_count": sum(row["review_status"] == "review" for row in ordered),
        "rejected_count": sum(row["review_status"] == "rejected" for row in ordered),
        "per_event": {event: {
            "record_count": sum(row["fire_id"] == event for row in ordered),
            "classes": dict(sorted(Counter(row["damage_label_normalized"] for row in ordered
                                            if row["fire_id"] == event).items())),
        } for event in events},
        "license_status": "local_QC_snapshot; training_and_redistribution_rights_unresolved",
        "training_ready": False, "known_limitations": limitations,
    }
    payload["checksum"] = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    return payload, ordered
