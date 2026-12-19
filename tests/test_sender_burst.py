from dataclasses import replace
from itertools import product

from oma.sender_burst import (
    Cap,
    Capture,
    Departure,
    assess,
    assess_pair,
    max_weighted_overlap,
    peak_bytes,
)


def test_weighted_overlap_at_shared_boundaries():
    assert max_weighted_overlap([(0, 8, 64), (8, 8, 12), (9, 20, 50)]) == 76
    assert max_weighted_overlap([(10, 9, 100), (0, 0, 1)]) == 1
    assert max_weighted_overlap([]) == 0


def test_event_at_right_edge_is_excluded():
    assert Departure("k", 1000, 1000, 20).starts(1000, certain=True) == (1, 1000, 20)
    assert Departure("k", 998, 1002, 20).starts(1000, certain=False) == (-1, 1002, 20)
    assert Departure("k", 998, 1002, 20).starts(1000, certain=True) == (3, 998, 20)


def test_events_outside_any_same_window_do_not_sum():
    assert peak_bytes(
        (Departure("a", 2, 2, 10), Departure("b", 1002, 1002, 30)),
        start_us=0,
        stop_us=2000,
        width_us=1000,
    ) == (30, 30)


def test_endpoint_uncertainty_can_change_peak_without_changing_total():
    assert peak_bytes(
        (Departure("a", 0, 4, 10), Departure("b", 1000, 1004, 30)),
        start_us=0,
        stop_us=2000,
        width_us=1000,
    ) == (30, 40)


def test_sweep_matches_direct_membership_and_bounds_all_realizations():
    intervals = [(lo, hi) for lo in range(5) for hi in range(lo, 5)]
    for a, b in product(intervals, repeat=2):
        events = Departure("a", *a, 7), Departure("b", *b, 11)
        for width in range(1, 6):
            starts = range(6 - width)
            expected = tuple(
                max(sum(e.useful_bytes for e in events if member(e, s, s + width)) for s in starts)
                for member in (
                    lambda e, s, t: s <= e.earliest_us and e.latest_us < t,
                    lambda e, s, t: s <= e.latest_us and e.earliest_us < t,
                )
            )
            actual = peak_bytes(events, start_us=0, stop_us=5, width_us=width)
            assert actual == expected
            for x, y in product(range(a[0], a[1] + 1), range(b[0], b[1] + 1)):
                realized = max(7 * (s <= x < s + width) + 11 * (s <= y < s + width) for s in starts)
                assert actual[0] <= realized <= actual[1]


def test_capture_exclusions_do_not_infer_a_zero_peak():
    e = Departure("same", -1, 2, 10)
    capture = Capture("r", "tx-completion", "ab", "one-stream", 0, 20, None, (e, e))
    assert capture.exclusions() == (
        "not_a_supported_sender_boundary",
        "incomplete_or_unknown_capture",
        "duplicate_event_key",
        "uncertain_capture_membership",
    )


def test_cap_decision_uses_both_inclusive_uncertainty_bounds():
    e = (Departure("a", 0, 4, 10), Departure("b", 1000, 1004, 30))
    c = Capture("r", "synthetic", "ab", "constant", 0, 2000, True, e)
    assert assess(c, Cap(1000, 29)).status == "above_cap"
    assert assess(c, Cap(1000, 30)).status == "inconclusive"
    assert assess(c, Cap(1000, 40)).status == "within_cap"
    assert assess(c, Cap(2001, 1000)).peak is None


def test_same_mean_does_not_clear_a_cap_or_substitute_for_scope():
    a = Capture(
        "a",
        "synthetic",
        "ab",
        "udp",
        0,
        1000,
        True,
        (Departure("1", 100, 100, 20), Departure("2", 600, 600, 20)),
    )
    b = replace(
        a, capture_id="b", events=(Departure("1", 100, 100, 20), Departure("2", 200, 200, 20))
    )
    assert assess_pair(a, b, Cap(500, 20)).status == "cap_violated"
    assert assess_pair(a, b, Cap(500, 40)).status == "both_within_cap"
    assert assess_pair(a, replace(b, boundary="tx-sched"), Cap(500, 20)).status == "unqualified"
    assert assess_pair(a, a, Cap(500, 20)).reasons == ("capture_reused",)
