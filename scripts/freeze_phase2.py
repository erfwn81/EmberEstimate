"""Validate and freeze an immutable LOCAL QC snapshot, with review cases and rights gates."""

import argparse
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

from emberestimate.manifest import canonical_bytes, create_manifest
from emberestimate.provenance import sha256
from emberestimate.schema import validate_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", type=Path,
                        default=Path("data/processed/emberestimate-pilot-v0.1"))
    parser.add_argument("--created-at", help="Fixed UTC timestamp for deterministic reproduction")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to replace an existing dataset version")
    records = json.loads((args.candidate / "records.json").read_text())
    decisions = json.loads(Path("configs/phase2-visual-decisions.json").read_text())
    reviewed = set(decisions["accepted_for_visual_linkage"])
    if not reviewed <= {row["record_id"] for row in records}:
        raise ValueError("Visual decisions refer to missing source records")
    for row in records:
        if row["dataset_version"] != decisions["dataset_version"]:
            raise ValueError("Visual decisions belong to a different dataset version")
        # Validate every file hash before copying; an ID alone does not prove pixel identity.
        for key, field in [("pre", "pre_image_path"), ("post", "post_image_path"),
                           ("mask", "mask_path")]:
            if sha256(args.candidate / row[field]) != row["asset_sha256"][key]:
                raise ValueError("Candidate asset checksum mismatch")
        if row["record_id"] in reviewed:
            row["review_reason"] = [reason for reason in row["review_reason"]
                                    if reason != "visual_review_pending"]
            row["visual_review"] = {"reviewer": decisions["reviewer"],
                                    "date": decisions["review_date"],
                                    "decision": "visual_linkage_accepted"}
            if not row["quality_flags"]:
                row["review_status"] = "accepted"
    validation = validate_dataset(records, args.candidate)
    if any(report["errors"] for report in validation):
        raise ValueError("Metadata validation failed; do not freeze")
    source_files = set(Path("data/pilot_metadata").glob("*.json"))
    source_files.update(Path("data/phase2/sources").glob("*.json"))
    source_files.update(Path("data/phase2/regions").glob("*/sources.json"))
    source_files.update(Path("data/phase2/regions").glob("*/*.tif"))
    implementation = [*Path("src/emberestimate").glob("*.py"), *Path("scripts").glob("*.py"),
                      *Path("configs").glob("phase2*.json"), Path("pyproject.toml")]
    source_versions = {
        "source_snapshot_sha256": {str(path): sha256(path) for path in sorted(source_files)},
        "implementation_sha256": {str(path): sha256(path) for path in sorted(implementation)},
        "registration_rules": "PHASE2_METHODS.md; 120 m local radius; fixed provisional thresholds",
        "note": "Source hashes include inspected metadata, not permission to redistribute inputs.",
    }
    created = args.created_at or datetime.now(UTC).isoformat()
    datetime.fromisoformat(created.replace("Z", "+00:00"))
    limitations = [
        "LOCAL QC snapshot, not a training-ready or public dataset release",
        "Most records need review; retain unmeasured local registration and association issues",
        "Some source rights (DINS and third-party NASA-hosted radar uses) are unresolved",
        "Maxar is noncommercial; no permission for commercial deployment or model-weight release",
        "Pilot neighborhoods are selected and do not represent regional class prevalence",
        "No major-damage examples; sparse minor damage; expert visible-label review needed",
        "Original labels/types are preserved; no class merging or random building split",
        "Registration is relative image QC with correlated references, not absolute accuracy",
        "NASA radar context is nominal 40 m, unvalidated, and is not an inspection label",
        "Visual review is by Codex, not an engineer or independent ground-truth adjudicator",
    ]
    manifest, ordered = create_manifest(records, created_at=created,
                                         source_versions=source_versions, limitations=limitations)
    args.output.mkdir(parents=True)
    for path in implementation:
        destination = args.output / "implementation" / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
    shutil.copytree(args.candidate / "assets", args.output / "assets")
    shutil.copytree(args.candidate / "gallery", args.output / "gallery")
    for name in ["diagnostics.json", "imagery_comparison.json"]:
        shutil.copy2(args.candidate / name, args.output / name)
    (args.output / "records.json").write_bytes(canonical_bytes(ordered))
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (args.output / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    print(json.dumps({key: manifest[key] for key in ["dataset_version", "record_count",
                     "accepted_count", "review_count", "rejected_count", "checksum",
                     "training_ready"]}, indent=2))


if __name__ == "__main__":
    main()
