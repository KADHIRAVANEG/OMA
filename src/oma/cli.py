"""Command line research runner. All files stay local."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from oma.analysis import break_even, distance_sweep, reliability_sweep, run
from oma.config import Scenario, load
from oma.models import Link
from oma.plots import generate


def export(results: list[dict[str, Any]], output: Path) -> None:
    """Export strict JSON (null for unavailable energy/latency) and flattened CSV."""
    # A second run with a smaller scenario roster otherwise leaves old JSON,
    # figures and a potentially inapplicable break-even summary in the bundle.
    # Never delete prior evidence; require a new or empty output directory.
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("output directory is not empty; choose a fresh directory")
    for result in results:
        (output / f"{result['scenario']}.json").write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n"
        )
    rows = [
        {"scenario": result["scenario"], **link} for result in results for link in result["links"]
    ]
    pd.json_normalize(rows).to_csv(output / "links.csv", index=False)
    print(
        pd.DataFrame(rows)[
            ["scenario", "id", "raw_bandwidth_bps", "useful_throughput_bps", "total_power_w"]
        ].to_string(index=False)
    )
    print("Analytical simulation only; all example parameters are hypothetical.")


def break_even_filename(scenario_names: set[str]) -> str:
    """Keep the usual name unless another export would occupy it."""
    occupied = {name.casefold() for name in scenario_names}
    if "break-even" not in occupied:
        return "break-even.json"
    stem = "break-even-summary"
    sequence = 2
    while stem in occupied:
        stem = f"break-even-summary-{sequence}"
        sequence += 1
    return f"{stem}.json"


@dataclass(frozen=True)
class ComparisonSource:
    filename: str
    scenario: str
    link_id: str
    link: Link

    def identity(self) -> dict[str, str]:
        return {"scenario": self.scenario, "link_id": self.link_id, "filename": self.filename}


def comparison_pair(
    paths: list[Path],
    scenarios: list[Scenario],
    root: Path,
    electrical: list[str] | None,
    optical: list[str] | None,
) -> tuple[ComparisonSource, ComparisonSource, str] | None:
    if (electrical is None) != (optical is None):
        raise ValueError("specify both --electrical and --optical or neither")
    sources = [
        ComparisonSource(path.relative_to(root).as_posix(), s.name, key, link)
        for path, s in zip(paths, scenarios, strict=True)
        for key, link in s.links.items()
    ]

    def choose(kind: str, selector: list[str] | None) -> ComparisonSource | None:
        if selector is None:
            return next((source for source in sources if source.link.kind == kind), None)
        matches = [source for source in sources if [source.scenario, source.link_id] == selector]
        if len(matches) != 1:
            raise ValueError(f"unknown or ambiguous {kind} comparison source: {selector!r}")
        if matches[0].link.kind != kind:
            raise ValueError(f"{kind} comparison source has wrong link kind: {selector!r}")
        return matches[0]

    e = choose("electrical", electrical)
    o = choose("optical", optical)
    if e is None or o is None:
        return None
    policy = (
        "sorted_filename_then_link_mapping_order"
        if electrical is None
        else "explicit_scenario_and_link_ids"
    )
    return e, o, policy


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="Validate all YAML scenarios")
    validate.add_argument("directory", type=Path)
    single = sub.add_parser("run", help="Run one scenario")
    single.add_argument("scenario", type=Path)
    single.add_argument("--output", type=Path, default=Path("results"))
    single.add_argument("--plots", action="store_true")
    benchmark = sub.add_parser("benchmark", help="Run scenarios, sweeps, break-even and figures")
    benchmark.add_argument("directory", type=Path)
    benchmark.add_argument("--output", type=Path, default=Path("results"))
    benchmark.add_argument(
        "--electrical", nargs=2, metavar=("SCENARIO", "LINK"), help="Explicit electrical source"
    )
    benchmark.add_argument(
        "--optical", nargs=2, metavar=("SCENARIO", "LINK"), help="Explicit optical source"
    )
    args = parser.parse_args()
    try:
        paths = [args.scenario] if args.command == "run" else sorted(args.directory.glob("*.yaml"))
        if not paths:
            raise ValueError("No YAML scenarios found")
        scenarios = [load(path) for path in paths]
        # Validate routing and failed-edge definitions, too.
        results = [run(scenario) for scenario in scenarios]
        scenario_names = {s.name.casefold() for s in scenarios}
        if len(scenario_names) != len(scenarios):
            raise ValueError("Scenario names must be unique ignoring case")
        if args.command == "validate":
            print(f"Validated {len(scenarios)} scenarios")
            return
        pair = (
            comparison_pair(paths, scenarios, args.directory, args.electrical, args.optical)
            if args.command == "benchmark"
            else None
        )
        export(results, args.output)
        if args.command == "benchmark" or args.plots:
            generate(scenarios, results, args.output / "plots")
        if args.command == "benchmark":
            if pair is not None:
                e, o, policy = pair
                summary = args.output / break_even_filename(scenario_names)
                comparison = break_even(e.link, o.link)
                comparison["selection_policy"] = policy
                comparison["comparison_sources"] = {
                    "electrical": e.identity(),
                    "optical": o.identity(),
                }
                summary.write_text(json.dumps(comparison, indent=2, allow_nan=False) + "\n")
                print(f"Break-even summary: {summary}")
            sweeps = [
                {"scenario": s.name, "id": key, **row}
                for s in scenarios
                for key, link in s.links.items()
                for row in distance_sweep(link)
            ]
            pd.DataFrame(sweeps).to_csv(args.output / "distance-sweep.csv", index=False)
            reliability = [
                {"scenario": scenario.name, "id": key, **row}
                for scenario in scenarios
                for key, link in scenario.links.items()
                for row in reliability_sweep(link)
            ]
            pd.DataFrame(reliability).to_csv(args.output / "reliability-sweep.csv", index=False)
    except (ValueError, OSError) as error:
        parser.exit(2, f"oma: {error}\n")


if __name__ == "__main__":
    main()
