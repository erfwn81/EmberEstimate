"""Write hypothetical sensitivity scenarios; no actual LA building values or losses."""

import csv
import json
from pathlib import Path

from ember_estimate.loss import estimate_loss


def main():
    assumptions = json.loads(Path("configs/loss/illustrative.json").read_text())
    destination = Path("reports/loss/sensitivity_analysis.csv")
    destination.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for multiplier in (0.6, 1.0, 1.6):
        for radius in (0.0, 0.1, 0.2):
            row = estimate_loss(
                [0.1, 0.1, 0.1, 0.2, 0.5],
                [300000 * multiplier, 500000 * multiplier, 800000 * multiplier],
                assumptions["ratio_lower"],
                assumptions["ratio_central"],
                assumptions["ratio_upper"],
                probability_radius=radius,
            )
            rows.append(
                {
                    "kind": "hypothetical_sensitivity_only",
                    "cost_multiplier": multiplier,
                    "probability_radius": radius,
                    **{
                        key: row[key]
                        for key in (
                            "expected_damage_ratio",
                            "expected_loss",
                            "lower_estimate",
                            "upper_estimate",
                            "interval_type",
                        )
                    },
                }
            )
    with destination.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("Hypothetical sensitivity scenarios:", len(rows))


if __name__ == "__main__":
    main()
