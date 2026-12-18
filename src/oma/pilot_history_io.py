"""Read the independent operator event log for the OMA pilot."""

import csv
from typing import TextIO

from oma.pilot_drift import Medium
from oma.pilot_history import LinkEvent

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
