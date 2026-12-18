"""Read the independent operator event log for the OMA pilot."""

import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

from oma.pilot_drift import Medium
from oma.pilot_history import LinkEvent, count_exposures, settling_issues, trace_history
from oma.pilot_timing import read_windows

_FIELDS = ["event_id", "start_us", "end_us", "after"]


def read_events(source: TextIO) -> tuple[LinkEvent, ...]:
    rows = csv.reader(source, strict=True)
    if next(rows, None) != _FIELDS:
        raise ValueError("expected CSV header event_id,start_us,end_us,after")
    result = []
    for line, row in enumerate(rows, start=2):
        if len(row) != len(_FIELDS):
            raise ValueError(f"event CSV row {line}: expected four fields")
        event_id, start, end, value = row
        after: Medium | None
        if value == "copper":
            after = "copper"
        elif value == "fiber":
            after = "fiber"
        elif value == "unknown":
            after = None
        else:
            raise ValueError(f"event CSV row {line}: after must be copper, fiber or unknown")
        try:
            event = LinkEvent(event_id, int(start), int(end), after)
        except ValueError as error:
            raise ValueError(f"event CSV row {line}: {error}") from error
        result.append(event)
    return tuple(result)


def _declared_medium(label: str) -> Medium | None:
    if label == "copper":
        return "copper"
    if label == "fiber":
        return "fiber"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows_csv", type=Path)
    parser.add_argument("events_csv", type=Path)
    parser.add_argument("--initial", choices=("copper", "fiber", "unknown"), default="unknown")
    parser.add_argument("--copper-min-us", type=int)
    parser.add_argument("--fiber-min-us", type=int)
    args = parser.parse_args(argv)
    try:
        if (args.copper_min_us is None) != (args.fiber_min_us is None):
            raise ValueError("provide both settling minima or neither")
        with args.windows_csv.open(encoding="utf-8", newline="") as window_stream:
            windows = read_windows(window_stream)
        with args.events_csv.open(encoding="utf-8", newline="") as event_stream:
            events = read_events(event_stream)
        history = trace_history(windows, events, initial=_declared_medium(args.initial))
        issues = None
        if args.copper_min_us is not None:
            issues = settling_issues(
                history, copper_min_us=args.copper_min_us, fiber_min_us=args.fiber_min_us
            )
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(
        json.dumps(
            {
                "initial_medium": args.initial,
                "windows": [asdict(row) for row in history],
                "counts": {
                    "copper": asdict(count_exposures(history, medium="copper")),
                    "fiber": asdict(count_exposures(history, medium="fiber")),
                },
                "settling_issues": issues,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
