"""Read the independent operator event log for the OMA pilot."""

import argparse
import csv
import hashlib
import io
import json
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

from oma.pilot_drift import Medium
from oma.pilot_history import (
    LinkEvent,
    ObservedSpan,
    count_exposures,
    coverage_issues,
    settling_issues,
    trace_history,
)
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
    parser.add_argument("--observed-start-us", type=int)
    parser.add_argument("--observed-end-us", type=int)
    parser.add_argument("--copper-min-us", type=int)
    parser.add_argument("--fiber-min-us", type=int)
    args = parser.parse_args(argv)
    try:
        if (args.copper_min_us is None) != (args.fiber_min_us is None):
            raise ValueError("provide both settling minima or neither")
        window_bytes = args.windows_csv.read_bytes()
        event_bytes = args.events_csv.read_bytes()
        windows = read_windows(io.StringIO(window_bytes.decode("utf-8"), newline=""))
        events = read_events(io.StringIO(event_bytes.decode("utf-8"), newline=""))
        if (args.observed_start_us is None) != (args.observed_end_us is None):
            raise ValueError("provide both observation span boundaries or neither")
        span = (
            None
            if args.observed_start_us is None
            else ObservedSpan(args.observed_start_us, args.observed_end_us)
        )
        capture = coverage_issues(windows, events, span)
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
                "timing_csv_sha256": hashlib.sha256(window_bytes).hexdigest(),
                "events_csv_sha256": hashlib.sha256(event_bytes).hexdigest(),
                "windows": [asdict(row) for row in history],
                "counts": {
                    "copper": asdict(count_exposures(history, medium="copper")),
                    "fiber": asdict(count_exposures(history, medium="fiber")),
                },
                "settling_issues": issues,
                "declared_observed_span": asdict(span) if span else None,
                "capture_issues": capture,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
