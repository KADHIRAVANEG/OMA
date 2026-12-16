"""Reproduce one-factor controls for the hypothetical matched-link study."""

import argparse
import json
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from oma.matched_link import Bounds, decimal_value, run, unique_config_object


@dataclass(frozen=True)
class Control:
    name: str
    medium: str
    field: str
    offset: Fraction

    def apply(self, config: dict[str, Any]) -> dict[str, Any]:
        medium = config[self.medium]
        original = Bounds.parse(medium[self.field], f"{self.medium}.{self.field}")
        shifted = [
            float(decimal_value(endpoint) + self.offset) for endpoint in (original.lo, original.hi)
        ]
        return {**config, self.medium: {**medium, self.field: shifted}}


CONTROLS = (
    Control("optical_idle_plus_0p18_w", "optical", "idle_w", Fraction("0.18")),
    Control("copper_fixed_loss_plus_3_db", "copper", "fixed_loss_db", Fraction("3")),
)


def screen(config: object) -> dict[str, Any]:
    """Change exactly one interval at a time; keep every result explicitly modeled."""
    baseline = run(config)
    assumed = baseline["assumptions"]
    cases = []

    def record(name: str, change: dict[str, object] | None, report: dict[str, Any]) -> None:
        rows = [
            {
                "distance_m": row["distance_m"],
                "utilization_per_direction": row["utilization_per_direction"],
                "copper_budget_status": row["copper"]["budget_status"],
                "optical_budget_status": row["optical"]["budget_status"],
                "strict_advantage_utilization_domains": row["strict_advantage_utilization_domains"],
                "optical_minus_copper_power_w": row["optical_minus_copper_power_w"],
                "comparison": row["comparison"],
            }
            for row in report["cases"]
        ]
        cases.append({"name": name, "change": change, "cases": rows})

    record("baseline", None, baseline)
    for control in CONTROLS:
        candidate = control.apply(assumed)
        record(
            control.name,
            {
                "field": f"{control.medium}.{control.field}",
                "baseline": assumed[control.medium][control.field],
                "perturbed": candidate[control.medium][control.field],
            },
            run(candidate),
        )
    return {
        "classification": baseline["classification"],
        "direction_rate_bps": baseline["direction_rate_bps"],
        "directions": baseline["directions"],
        "baseline_assumptions": assumed,
        "variants": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(
            args.config.read_text(encoding="utf-8"), object_pairs_hook=unique_config_object
        )
        print(json.dumps(screen(config), indent=2, allow_nan=False))
    except (OSError, OverflowError, ValueError) as error:
        parser.exit(2, f"oma matched-link controls: {error}\n")


if __name__ == "__main__":
    main()
