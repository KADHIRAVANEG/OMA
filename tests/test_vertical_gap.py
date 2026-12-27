"""Single-section screening and reporting of uncertain vertical clearance."""

from itertools import combinations_with_replacement, product

import pytest

from oma.mount_pitch import (
    LocalVerticalGap,
    VerticalInterval,
    screen_local_vertical_gap,
)


def test_nominal_options_cannot_mix_underneath_and_overhead_clearance():
    # Invented nominal cross-section, not an observed enclosure.
    short_under = screen_local_vertical_gap(VerticalInterval(1000, 1000), VerticalInterval(0, 0), 0)
    tall_under = screen_local_vertical_gap(
        VerticalInterval(1000, 1000), VerticalInterval(2500, 2500), 0
    )
    short_above = screen_local_vertical_gap(
        VerticalInterval(4940, 4940), VerticalInterval(7000, 7000), 0
    )
    tall_above = screen_local_vertical_gap(
        VerticalInterval(7440, 7440), VerticalInterval(7000, 7000), 0
    )
    assert (short_under.state, short_above.state) == (
        "obstruction",
        "clear_within_bounds",
    )
    assert (tall_under.state, tall_above.state) == (
        "clear_within_bounds",
        "obstruction",
    )


def test_gap_bound_and_common_datum_translation():
    assert screen_local_vertical_gap(VerticalInterval(10, 20), VerticalInterval(19, 30), 0) == (
        LocalVerticalGap("unresolved", -1, 20)
    )
    for shift in (-1000, 0, 1000):
        a = VerticalInterval(10 + shift, 20 + shift)
        b = VerticalInterval(30 + shift, 40 + shift)
        assert screen_local_vertical_gap(a, b, 10) == LocalVerticalGap(
            "clear_within_bounds", 10, 30
        )
        assert screen_local_vertical_gap(a, b, 30) == LocalVerticalGap("unresolved", 10, 30)
        assert screen_local_vertical_gap(a, b, 31) == LocalVerticalGap("obstruction", 10, 30)


def test_all_small_integer_bound_pairs_against_exhaustive_oracle():
    intervals = list(combinations_with_replacement(range(-2, 3), 2))
    for (alo, ahi), (blo, bhi), required in product(intervals, intervals, range(5)):
        gaps = [b - a for a in range(alo, ahi + 1) for b in range(blo, bhi + 1)]
        passing = [gap >= required for gap in gaps]
        expected = (
            "clear_within_bounds"
            if all(passing)
            else "obstruction"
            if not any(passing)
            else "unresolved"
        )
        assert screen_local_vertical_gap(
            VerticalInterval(alo, ahi), VerticalInterval(blo, bhi), required
        ) == (LocalVerticalGap(expected, min(gaps), max(gaps)))


def test_invalid_bounds_and_gap():
    for pair in ((3, 2), (True, 2), (0, 1.5)):
        with pytest.raises(ValueError):
            VerticalInterval(*pair)
    for gap in (-1, True, 1.5):
        with pytest.raises(ValueError):
            screen_local_vertical_gap(VerticalInterval(0, 0), VerticalInterval(0, 0), gap)
