"""Replay a declared pilot timing block from a small, strict CSV file."""

import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path
from typing import TextIO

from oma.pilot_drift import Medium, TimedWindow, additive_drift_bound_mw, counterbalanced_timing

_FIELDS = ["run_id", "medium", "start_us", "end_us"]


def read_windows(source: TextIO) -> tuple[TimedWindow, ...]:
    rows = csv.reader(source, strict=True)
    if next(rows, None) != _FIELDS:
        raise ValueError("expected CSV header run_id,medium,start_us,end_us")
    windows = []
    for line, row in enumerate(rows, start=2):
        if len(row) != len(_FIELDS):
            raise ValueError(f"CSV row {line}: expected four fields")
        run_id, medium, start, end = row
        if medium not in ("copper", "fiber"):
            raise ValueError(f"CSV row {line}: medium must be copper or fiber")
        try:
            typed_medium: Medium = "copper" if medium == "copper" else "fiber"
            windows.append(TimedWindow(run_id, typed_medium, int(start), int(end)))
        except ValueError as error:
            raise ValueError(f"CSV row {line}: {error}") from error
    return tuple(windows)


def _coefficient(text: str) -> Fraction:
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("expected an exact numeric coefficient") from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows_csv", type=Path)
    parser.add_argument("--origin-us", required=True, type=int)
    parser.add_argument("--first", required=True, choices=("copper", "fiber"))
    parser.add_argument("--linear-limit", type=_coefficient, help="mW/minute")
    parser.add_argument("--quadratic-limit", type=_coefficient, help="mW/minute squared")
    args = parser.parse_args(argv)
    try:
        if (args.linear_limit is None) != (args.quadratic_limit is None):
            raise ValueError("provide both drift coefficient limits or neither")
        with args.windows_csv.open(encoding="utf-8", newline="") as stream:
            windows = read_windows(stream)
        timing = counterbalanced_timing(windows, origin_us=args.origin_us, first=args.first)
        bias = None
        if args.linear_limit is not None:
            bias = str(
                additive_drift_bound_mw(
                    timing,
                    max_linear_mw_per_minute=args.linear_limit,
                    max_quadratic_mw_per_minute_squared=args.quadratic_limit,
                )
            )
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(
        json.dumps(
            {
                "origin_us": args.origin_us,
                "first_medium": args.first,
                "copper_runs": timing.copper_runs,
                "fiber_runs": timing.fiber_runs,
                "fiber_minus_copper_mean_minutes": str(timing.delta_minutes),
                "fiber_minus_copper_mean_minutes_squared": str(timing.delta_minutes_squared),
                "shared_additive_drift_bound_mw": bias,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
