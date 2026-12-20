from dataclasses import replace
from itertools import combinations, product

import pytest

from oma.meter_aperture import Bounds
from oma.pilot_idle import IdleWindow, LinkRecord, Workload, assess_links, covered_us, qualify

WINDOW = IdleWindow(
    "idle-1", "epoch1", "copper path", ("switch A uplink", "switch B uplink"), 10, 20
)


def test_declared_path_and_power_window() -> None:
    with pytest.raises(ValueError, match="distinct"):
        replace(WINDOW, endpoints=("A", "A"))
    with pytest.raises(ValueError, match="identity"):
        replace(WINDOW, epoch="")
    with pytest.raises(ValueError, match="half-open"):
        replace(WINDOW, start_us=20)


def record(i: str, endpoint: int, a: int, b: int, *, down: bool = False) -> LinkRecord:
    return LinkRecord(
        i,
        WINDOW.capture,
        WINDOW.endpoints[endpoint],
        WINDOW.epoch,
        WINDOW.profile,
        "no_link" if down else "linked",
        Bounds(a, a),
        Bounds(b, b),
    )


def test_link_boundaries_do_not_turn_points_into_spans() -> None:
    row = replace(record("a", 0, 8, 22), start_us=Bounds(8, 11), end_us=Bounds(19, 22))
    assert row.inner == (11, 19)
    assert row.outer == (8, 22)
    with pytest.raises(ValueError, match="zero-support"):
        record("a", 0, 10, 10)
    with pytest.raises(ValueError, match="ordered"):
        replace(row, end_us=Bounds(10, 22))


def test_union_neither_double_counts_nor_fills_holes() -> None:
    assert covered_us(((7, 14), (10, 14), (16, 19), (19, 21), (15, 15)), 10, 20) == 8
    assert covered_us(((8, 15), (15, 21)), 10, 20) == 10
    assert covered_us(((3, 10), (20, 25)), 10, 20) == 0


def test_each_endpoint_needs_continuous_positive_evidence() -> None:
    a, b = record("a", 0, 9, 21), record("b", 1, 9, 21)
    assert tuple(x.state for x in assess_links(WINDOW, (a, b))) == ("linked", "linked")
    assert assess_links(WINDOW, (a,))[1].state == "unknown"
    down = record("c", 1, 14, 16, down=True)
    assert assess_links(WINDOW, (a, b, down))[1].state == "contradiction"
    assert assess_links(WINDOW, (a, down))[1].state == "no_link"
    fuzzy = replace(down, start_us=Bounds(14, 15), end_us=Bounds(15, 16))
    assert assess_links(WINDOW, (a, b, fuzzy))[1].state == "unknown"
    with pytest.raises(ValueError, match="reused"):
        assess_links(WINDOW, (a, a))
    with pytest.raises(ValueError, match="match the accepted"):
        assess_links(WINDOW, (a, replace(b, epoch="rebooted")))


def workload() -> Workload:
    return Workload("both app logs", WINDOW.capture, WINDOW.epoch, 10, 20, 0, 0, 0, 0)


def test_no_delivery_does_not_establish_idle_if_traffic_was_offered() -> None:
    w = workload()
    assert w.classify(WINDOW) == "idle"
    assert replace(w, offered_ba_b=1, delivered_ab_b=None).classify(WINDOW) == "active"
    assert replace(w, offered_ba_b=None).classify(WINDOW) == "unknown"
    assert replace(w, end_us=19).classify(WINDOW) == "unknown"


def test_power_eligibility_is_an_explicit_conjunction() -> None:
    a, b = record("a", 0, 9, 21), record("b", 1, 9, 21)
    assert qualify(WINDOW, (a, b), workload()).state == "qualified_linked_idle"
    assert qualify(WINDOW, (a, b), None).state == "unresolved"
    assert qualify(WINDOW, (a,), workload()).state == "unresolved"
    assert qualify(WINDOW, (a, b), replace(workload(), offered_ab_b=1)).state == "not_linked_idle"
    down = record("c", 1, 14, 16, down=True)
    assert qualify(WINDOW, (a, down), workload()).state == "not_linked_idle"
    assert qualify(WINDOW, (a, b, down), workload()).state == "contradiction"
    with pytest.raises(ValueError, match="collides"):
        qualify(WINDOW, (a, b), replace(workload(), evidence="a"))


def test_interval_union_matches_exhaustive_integer_oracle() -> None:
    spans = tuple(combinations(range(6), 2))
    for rows in product(spans, repeat=3):
        want = sum(any(a <= t < b for a, b in rows) for t in range(1, 4))
        assert covered_us(rows, 1, 4) == want
