"""Check piecewise current/PF evidence without assuming an average range."""

from collections.abc import Mapping
from dataclasses import dataclass

from oma.meter_coverage import MeterInterval, find_gaps
from oma.meter_operating_screen import MeterOperatingRow, RowStatus


@dataclass(frozen=True)
class RangeSpan:
    """Bounded load and selected accuracy-row identity for the entire support."""

    scope: str
    support: MeterInterval
    row_id: str | None
    current_ua: tuple[int, int] | None
    pf_ppm: tuple[int, int] | None


@dataclass(frozen=True)
class RangeHistoryScreen:
    gaps: tuple[MeterInterval, ...]
    unidentified_rows: tuple[MeterInterval, ...]
    outside_rows: tuple[MeterInterval, ...]
    unresolved_bounds: tuple[MeterInterval, ...]

    @property
    def passes_current_pf_screen(self) -> bool:
        return not (
            self.gaps or self.unidentified_rows or self.outside_rows or self.unresolved_bounds
        )


def screen_range_history(
    window: MeterInterval,
    scope: str,
    spans: tuple[RangeSpan, ...],
    rows: Mapping[str, MeterOperatingRow],
) -> RangeHistoryScreen:
    """Assess a chronological partition on one meter channel/session clock."""
    if not scope.strip() or any(row.scope != scope for row in spans):
        raise ValueError("range supports must match the accepted instrument evidence scope")
    gaps = find_gaps(window, tuple(row.support for row in spans))
    unidentified: list[MeterInterval] = []
    states: dict[RowStatus, list[MeterInterval]] = {
        "outside_row": [],
        "unresolved": [],
        "passes_current_pf_screen": [],
    }
    for span in spans:
        spec = rows.get(span.row_id) if span.row_id is not None else None
        if spec is None:
            unidentified.append(span.support)
        else:
            result = spec.screen(current_ua=span.current_ua, pf_ppm=span.pf_ppm)
            if result != "passes_current_pf_screen":
                states[result].append(span.support)
    return RangeHistoryScreen(
        gaps, tuple(unidentified), tuple(states["outside_row"]), tuple(states["unresolved"])
    )
