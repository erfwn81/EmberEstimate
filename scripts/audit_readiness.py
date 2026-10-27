"""Address-free reason inventory and recovery ledger; never changes a source record."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def category(reason):
    if any(word in reason for word in ("footprint", "geometry", "duplicate", "multiple", "shared")):
        return "better_footprint_and_identity_adjudication"
    if any(word in reason for word in ("alignment", "registration", "nodata", "crop", "imagery")):
        return "better_imagery_or_audited_local_controls"
    return "expert_visual_or_source_adjudication"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset", type=Path, default=Path("data/processed/emberestimate-pilot-v0.1")
    )
    parser.add_argument("--output", type=Path, default=Path("outputs/readiness"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    records = json.loads((args.dataset / "records.json").read_text())
    reasons, ledger = Counter(), []
    for row in records:
        if row["review_status"] != "review":
            continue
        exact = sorted(set(row["quality_flags"] + row["review_reason"]))
        for reason in exact:
            reasons[row["fire_id"], reason, category(reason)] += 1
        ledger.append(
            {
                "record_id": row["record_id"],
                "original_status": "review",
                "original_reasons": exact,
                "recovery_method": "none_justified",
                "evidence": ["immutable v0.1 QC", "Phase 2 failed conservative trials"],
                "new_status": "review",
                "reviewer_requirement": sorted({category(reason) for reason in exact}),
                "source_provenance": {
                    "dataset": row["dataset_version"],
                    "asset_sha256": row["asset_sha256"],
                },
            }
        )
    (args.output / "recovery_ledger.json").write_text(json.dumps(ledger, indent=2) + "\n")
    with (args.output / "review_reasons.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["event", "exact_reason", "required_action", "count"])
        writer.writerows([*key, count] for key, count in sorted(reasons.items()))
    counts = {
        "total": len(records),
        "accepted": sum(r["review_status"] == "accepted" for r in records),
        "review": len(ledger),
        "real_training_eligible": 0,
        "automatic_recoveries": 0,
        "fundamentally_unusable_proven": 0,
        "gate": "D_synthetic_software_only",
        "new_candidate_created": False,
        "note": "Reasons overlap. A flag alone does not establish irrecoverability.",
    }
    (args.output / "summary.json").write_text(json.dumps(counts, indent=2) + "\n")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
