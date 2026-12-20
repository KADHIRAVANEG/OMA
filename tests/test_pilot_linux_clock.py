from dataclasses import replace

import pytest

from oma.pilot_linux_clock import (
    ClockBracket,
    ClockRead,
    ClockSession,
    local_growth,
    nonnegative_growth,
)


def test_offset_retains_read_uncertainty_and_can_be_negative() -> None:
    assert ClockBracket(100, 105, 108).offset == (-3, 5)
    assert ClockBracket(100, 90, 100).offset == (-10, -10)


@pytest.mark.parametrize("values", [(3, 2, 1), (1, -2, 3), (True, 2, 3), (1, 2.1, 3)])
def test_rejects_invalid_read_triples(values) -> None:
    with pytest.raises(ValueError):
        ClockBracket(*values)


def test_offset_growth_cancels_fixed_namespace_offset() -> None:
    s = ClockSession("traffic-host", "boot-a", "namespace-a", "trial-a")
    a = ClockRead(s, ClockBracket(100, 90, 102))
    b = ClockRead(s, ClockBracket(500, 492, 503))
    assert local_growth(a, b) == (-1, 4)


@pytest.mark.parametrize("field", ["host", "boot", "namespace", "capture"])
def test_growth_cannot_mix_clock_provenance(field) -> None:
    s = ClockSession("host", "boot", "ns", "trial")
    a = ClockRead(s, ClockBracket(1, 1, 1))
    b = ClockRead(replace(s, **{field: "other"}), ClockBracket(2, 2, 2))
    with pytest.raises(ValueError, match="do not share"):
        local_growth(a, b)


@pytest.mark.parametrize("stop", [ClockBracket(1, 4, 9), ClockBracket(4, 1, 9)])
def test_growth_rejects_overlapping_or_reversed_reads(stop) -> None:
    s = ClockSession("host", "boot", "ns", "trial")
    with pytest.raises(ValueError, match="out of order"):
        local_growth(ClockRead(s, ClockBracket(1, 2, 3)), ClockRead(s, stop))


def test_growth_intersects_nonnegative_support_but_does_not_hide_shrinkage() -> None:
    session = ClockSession("host", "boot", "ns", "trial")
    a = ClockRead(session, ClockBracket(10, 20, 12))
    b = ClockRead(session, ClockBracket(50, 59, 52))
    c = ClockRead(session, ClockBracket(50, 55, 52))
    assert nonnegative_growth(a, b) == (0, 1)
    with pytest.raises(ValueError, match="offset shrank"):
        nonnegative_growth(a, c)
