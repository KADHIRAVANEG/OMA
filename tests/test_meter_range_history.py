"""The fixture is invented and contains no meter measurements."""

import pytest

from oma.meter_coverage import MeterInterval
from oma.meter_operating_screen import MeterOperatingRow
from oma.meter_range_history import RangeSpan, screen_range_history

WINDOW = MeterInterval(0, 100)
SCOPE = "meter-a/channel-1/epoch-2"
ROWS = {
    "low": MeterOperatingRow(40_000, 400_000, 990_000),
    "high": MeterOperatingRow(400_000, 4_000_000, 990_000),
}


def span(start: int, end: int, row_id: str | None, current: int, scope: str = SCOPE) -> RangeSpan:
    return RangeSpan(
        scope, MeterInterval(start, end), row_id, (current, current), (999_000, 999_000)
    )


def test_each_segment_is_checked_against_its_own_witnessed_row() -> None:
    passing = (span(0, 50, "low", 300_000), span(50, 100, "high", 600_000))
    assert screen_range_history(WINDOW, SCOPE, passing, ROWS).passes_current_pf_screen
    stale = (span(0, 50, "high", 300_000), passing[1])
    # An aggregate 450 mA would pass the high-row current screen; this half does not.
    result = screen_range_history(WINDOW, SCOPE, stale, ROWS)
    assert result.outside_rows == (MeterInterval(0, 50),)
    assert not result.passes_current_pf_screen


def test_gap_unknown_range_and_straddling_bound_are_distinct() -> None:
    record = (
        span(0, 40, "low", 300_000),
        span(41, 75, None, 600_000),
        RangeSpan(SCOPE, MeterInterval(75, 100), "high", (390_000, 620_000), (999_000, 999_000)),
    )
    result = screen_range_history(WINDOW, SCOPE, record, ROWS)
    assert result.gaps == (MeterInterval(40, 41),)
    assert result.unidentified_rows == (MeterInterval(41, 75),)
    assert result.unresolved_bounds == (MeterInterval(75, 100),)
    assert not result.passes_current_pf_screen


@pytest.mark.parametrize("row_id", ["uncatalogued", None])
def test_unknown_range_not_inferred_from_current(row_id: str | None) -> None:
    result = screen_range_history(WINDOW, SCOPE, (span(0, 100, row_id, 600_000),), ROWS)
    assert result.unidentified_rows == (WINDOW,)
    assert not result.passes_current_pf_screen


@pytest.mark.parametrize(
    "record",
    [
        (span(0, 51, "low", 300_000), span(50, 100, "high", 600_000)),
        (span(0, 100, "low", 300_000, "other-epoch"),),
        (span(-1, 100, "low", 300_000),),
    ],
)
def test_overlapping_wrong_scope_or_unaligned_support_rejected(
    record: tuple[RangeSpan, ...],
) -> None:
    with pytest.raises(ValueError):
        screen_range_history(WINDOW, SCOPE, record, ROWS)
