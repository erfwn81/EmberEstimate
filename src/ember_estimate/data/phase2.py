"""Read-only view adapter for Phase 2 records; never promotes training eligibility."""

import json
from pathlib import Path

DINS5 = {"no_visible_damage": 0, "affected": 1, "minor": 2, "major": 3, "destroyed": 4}


def phase2_records(dataset):
    root = Path(dataset)
    rows = json.loads((root / "records.json").read_text())
    return [
        row
        | {
            "taxonomy": "DINS5",
            "label_index": DINS5.get(row["damage_label_normalized"], -1),
            "label_original": row["damage_label_original"],
            "structure_type": row["structure_type_original"],
            "synthetic": False,
            "rights_training": "unresolved",
            "rights_evidence": None,
            "tile_id": "phase2-local-region:" + row["fire_id"],
            "crop_group": "phase2-local-region:" + row["fire_id"],
            "context": [
                float(
                    row.get("nasa_auxiliary_features", {}).get("nasa_radar_change_fraction_60m")
                    or 0
                ),
                float(row.get("nasa_auxiliary_features", {}).get("nasa_valid_pixel", False)),
            ],
            "context_source_date": row["nasa_source_date"],
            "assessment_cutoff": row["post_capture_date"],
            "context_rights": "unresolved",
        }
        for row in rows
    ]
