from dataclasses import replace
from itertools import product

import pytest

from oma.pilot_linux_clock import (
    ClockBracket,
    ClockRead,
    ClockSession,
    ReadPair,
    ServiceWindow,
    SuspendBounds,
    combine_hosts,
    local_growth,
    nonnegative_growth,
    scoped_growth,
    service_bounds,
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


def point(session: ClockSession, steady: int, offset: int) -> ClockRead:
    return ClockRead(session, ClockBracket(steady, steady + offset, steady))


def test_only_a_strict_pair_has_the_claimed_scope() -> None:
    session = ClockSession("host", "boot", "ns", "trial")
    window = ServiceWindow(session, 10, 90)
    outer = ReadPair(point(session, 9, 0), point(session, 91, 20))
    inner = ReadPair(point(session, 11, 0), point(session, 89, 20))
    assert scoped_growth(window, outer, outer=True) == (20, 20)
    assert scoped_growth(window, inner, outer=False) == (20, 20)
    with pytest.raises(ValueError, match="strictly bracket"):
        scoped_growth(window, outer, outer=False)
    tied = ReadPair(point(session, 10, 0), point(session, 91, 0))
    with pytest.raises(ValueError, match="strictly bracket"):
        scoped_growth(window, tied, outer=True)
    with pytest.raises(ValueError, match="service capture"):
        scoped_growth(
            replace(window, session=replace(session, capture="other")), inner, outer=False
        )


def test_guard_band_excess_alone_does_not_reject_the_service_window() -> None:
    session = ClockSession("host", "boot", "ns", "trial")
    window = ServiceWindow(session, 10, 90)
    inner = ReadPair(point(session, 11, 0), point(session, 89, 20))
    outer = ReadPair(point(session, 9, 0), point(session, 91, 20))
    assert service_bounds(window, outer=outer, inner=None).qualify(10) == "unknown"
    assert service_bounds(window, outer=None, inner=inner).qualify(10) == "exceeds_allowance"
    assert service_bounds(window, outer=outer, inner=inner).qualify(20) == "within_allowance"
    assert service_bounds(window, outer=None, inner=None).qualify(20) == "unknown"


def test_overlapping_individual_bounds_do_not_hide_inconsistent_guard() -> None:
    session = ClockSession("host", "boot", "ns", "trial")
    outer = ReadPair(point(session, 9, 5), point(session, 91, 20))
    inner = ReadPair(point(session, 11, 3), point(session, 89, 13))
    window = ServiceWindow(session, 10, 90)
    assert service_bounds(window, outer=outer, inner=None).upper_ns == 15
    assert service_bounds(window, outer=None, inner=inner).lower_ns == 10
    with pytest.raises(ValueError, match="offset shrank"):
        service_bounds(window, outer=outer, inner=inner)


def test_predeclared_roster_cannot_qualify_on_surviving_host_alone() -> None:
    a = ClockSession("a", "boot", "ns", "trial-a")
    b = ClockSession("b", "boot", "ns", "trial-b")
    clean = SuspendBounds(0, 4)
    excess = SuspendBounds(11, None)
    assert combine_hosts((a, b), {a: clean}, 10) == (
        "unknown",
        {"a": "within_allowance", "b": "unknown"},
    )
    assert combine_hosts((a, b), {a: clean, b: clean}, 10)[0] == "within_allowance"
    assert combine_hosts((a, b), {b: excess}, 10)[0] == "exceeds_allowance"
    with pytest.raises(ValueError, match="outside"):
        combine_hosts((a, b), {replace(b, boot="other"): clean}, 10)
    with pytest.raises(ValueError, match="distinct"):
        combine_hosts((a, replace(a, capture="other")), {}, 10)


def test_service_bounds_match_enumerated_monotone_offset_histories() -> None:
    session = ClockSession("host", "boot", "ns", "trial")
    window = ServiceWindow(session, 20, 50)
    offsets = range(3)
    intervals = ((0, 0), (0, 2), (1, 2), (2, 2))
    for witnesses in product(intervals, repeat=4):
        reads = [
            ClockRead(session, ClockBracket(t, t + hi, t + hi - lo))
            for t, (lo, hi) in zip((10, 30, 40, 60), witnesses, strict=True)
        ]
        histories = [
            history[4] - history[1]
            for history in product(offsets, repeat=6)
            if list(history) == sorted(history)
            and all(
                lo <= history[i] <= hi for i, (lo, hi) in zip((0, 2, 3, 5), witnesses, strict=True)
            )
        ]
        outer = ReadPair(reads[0], reads[3])
        inner = ReadPair(reads[1], reads[2])
        if histories:
            result = service_bounds(window, outer=outer, inner=inner)
            assert (result.lower_ns, result.upper_ns) == (min(histories), max(histories))
        else:
            with pytest.raises(ValueError, match="offset shrank"):
                service_bounds(window, outer=outer, inner=inner)
