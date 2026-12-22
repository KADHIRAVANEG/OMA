"""Synthetic offered-stream fixtures; no PHY or power measurement."""

from itertools import product

import pytest

from oma.sender_burst import Capture, Departure, peak_bytes
from oma.sender_empty_windows import empty_starts


def capture(times: tuple[int | tuple[int, int], ...], *, complete: bool | None = True) -> Capture:
    bounds = [item if isinstance(item, tuple) else (item, item) for item in times]
    events = tuple(Departure(str(i), a, b, 256) for i, (a, b) in enumerate(bounds))
    return Capture("fixture", "synthetic", "ab", "fixed", 0, 13, complete, events)


def test_equal_rates_peaks_and_endpoint_times_can_hide_different_empty_counts() -> None:
    first = capture((0, 2, 3, 4, 12))
    second = capture((0, 1, 2, 5, 12))
    assert first.total_bytes == second.total_bytes == 1280
    for width, peak in [(2, 512), (3, 768), (4, 768)]:
        for c in (first, second):
            assert peak_bytes(c.events, start_us=0, stop_us=13, width_us=width) == (peak, peak)
    assert empty_starts(first, width_us=3) == (5, 5)
    assert empty_starts(second, width_us=3) == (4, 4)


@pytest.mark.parametrize("width", [1, 3, 6, 13])
def test_uncertainty_bounds_every_realization_on_the_grid(width: int) -> None:
    c = capture(((0, 2), (3, 5), (3, 4), (11, 12)))
    low, high = empty_starts(c, width_us=width)
    for times in product(range(0, 3), range(3, 6), range(3, 5), range(11, 13)):
        empty = sum(
            not any(start <= time < start + width for time in times) for start in range(14 - width)
        )
        assert low <= empty <= high
        assert empty_starts(capture(times), width_us=width) == (empty, empty)


def test_no_offers_requires_complete_coverage() -> None:
    assert empty_starts(capture(()), width_us=3) == (11, 11)
    with pytest.raises(ValueError, match="incomplete_or_unknown_capture"):
        empty_starts(capture((), complete=None), width_us=3)


def test_timestamp_touching_right_capture_boundary_is_not_silently_removed() -> None:
    with pytest.raises(ValueError, match="uncertain_capture_membership"):
        empty_starts(capture(((12, 13),)), width_us=3)
