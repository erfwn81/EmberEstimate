"""Illustrative structural-loss envelopes from model probabilities (not actual losses).

Feeds per-building 3-class probabilities from the frozen model into the existing loss module
with the documented hypothetical assumptions (configs/loss/illustrative_3class.json). Block and
event totals are sums of scenario bounds, not confidence intervals, and no building value is
observed: every building shares one hypothetical cost interval.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from ember_estimate.loss import aggregate_losses, estimate_loss


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path, nargs="+")
    parser.add_argument("--assumptions", type=Path,
                        default=Path("configs/loss/illustrative_3class.json"))
    parser.add_argument("--out", type=Path, default=Path("outputs/phase3/loss"))
    parser.add_argument("--eligible-only", action="store_true", default=True)
    args = parser.parse_args()
    assumptions = json.loads(args.assumptions.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"illustrative": True, "assumptions": assumptions, "events": {}}
    for path in args.predictions:
        collection = json.loads(path.read_text())
        event = collection["properties"]["event"]
        by_block = defaultdict(list)
        rows = []
        for feature in collection["features"]:
            properties = feature["properties"]
            if "p_3class" not in properties:
                raise ValueError("3-class probabilities required (run with --extra-model)")
            if args.eligible_only and properties["tier"] not in ("tier_A", "tier_B"):
                continue
            p = properties["p_3class"]
            row = estimate_loss([p["no_damage"], p["damaged"], p["destroyed"]],
                                assumptions["cost_scenario_usd"], assumptions["ratio_lower"],
                                assumptions["ratio_central"], assumptions["ratio_upper"],
                                probability_radius=assumptions["probability_radius"],
                                source=assumptions["source"], vintage=assumptions["vintage"],
                                building_id=properties["record_id"])
            rows.append(row)
            by_block[properties["block"]].append(row)
        report["events"][event] = {
            "event_total": aggregate_losses(rows),
            "blocks": {block: aggregate_losses(items) for block, items in sorted(
                by_block.items())}}
        total = report["events"][event]["event_total"]
        low, mid, high = (total[k] / 1e9 for k in ("lower_estimate", "expected_loss",
                                                   "upper_estimate"))
        print(f"{event}: {total['buildings']} buildings; illustrative central ${mid:.2f} B, "
              f"envelope ${low:.2f}–{high:.2f} B (hypothetical cost, not actual losses)")
    (args.out / "illustrative_loss.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
