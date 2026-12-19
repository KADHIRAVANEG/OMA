from dataclasses import replace
from itertools import product

from oma.duplex_phase import (
    Alignment,
    Event,
    Trace,
    assess,
    offset_candidates,
    peak_at_offset,
    peak_bounds,
)


def test_opposite_direction_events_can_coincide():
    a, b = (Event("sequence-1", 101, 64),), (Event("sequence-1", 100, 32),)
    assert peak_at_offset(a, b, 1, 1) == 96


def test_exact_width_is_not_same_window():
    a, b = (Event("a", 40, 20),), (Event("b", 140, 30),)
    assert peak_at_offset(a, b, 100, 0) == 30
    assert peak_at_offset(a, b, 100, -1) == 50


def test_offset_candidates_keep_entry_and_exit_with_strict_width():
    a, b = (Event("a", 20, 10),), (Event("b", 30, 10),)
    assert offset_candidates(a, b, 5, -100, 100) == (-100, -14, -5)
    assert offset_candidates(a, b, 5, -14, -6) == (-14,)
    assert offset_candidates(a, b, 5, -6, -5) == (-6, -5)


def test_shared_offset_cannot_move_each_packet_independently():
    a = (Event("a", 100, 10),)
    b = Event("b1", 90, 10), Event("b2", 110, 10)
    assert peak_bounds(a, b, 2, -10, 10) == (10, 20)


def test_large_offset_interval_does_not_require_one_evaluation_per_microsecond():
    a, b = (Event("a", 0, 3),), (Event("b", 1, 5),)
    assert peak_bounds(a, b, 10, -(10**12), 10**12) == (5, 8)


def test_breakpoint_search_matches_a_direct_weighted_window_oracle():
    locations = tuple(product(range(3), repeat=2))
    for xs, ys, width in product(locations, locations, range(1, 4)):
        a = tuple(Event(str(i), t, i + 1) for i, t in enumerate(xs))
        b = tuple(Event(str(i), t, i + 4) for i, t in enumerate(ys))
        brute = []
        for offset in range(-3, 4):
            events = [(t, i + 1) for i, t in enumerate(xs)]
            events += [(t + offset, i + 4) for i, t in enumerate(ys)]
            brute.append(max(sum(w for t, w in events if s <= t < s + width) for s in range(-6, 6)))
        assert peak_bounds(a, b, width, -3, 3) == (min(brute), max(brute))


def trace(key, direction, times):
    return Trace(
        key,
        "trial",
        direction,
        "synthetic",
        "udp",
        -100,
        2100,
        True,
        tuple(Event(str(i), t, 256) for i, t in enumerate(times)),
    )


def test_trace_eligibility_is_not_inferred_from_event_presence():
    row = Trace(
        "x", "r", "ab", "synthetic", "udp", 0, 100, None, (Event("a", 100, 8), Event("a", 100, 8))
    )
    assert row.exclusions() == (
        "unknown_or_incomplete_trace",
        "duplicate_within_direction",
        "event_outside_capture_coverage",
    )


def test_offset_must_preserve_both_coverage_and_event_membership():
    a, b = trace("x", "ab", [10]), trace("y", "ba", [1, 1990])
    assert not Alignment(0, 2000, -1, 9, "synthetic").exclusions(a, b)
    assert Alignment(0, 2000, -2, 10, None).exclusions(a, b) == (
        "unbounded_relative_clock",
        "offset_can_change_analyzed_event_membership",
    )
    assert "coverage_incomplete_for_some_offsets" in Alignment(
        0, 2000, -101, 101, "synthetic"
    ).exclusions(a, b)


def test_qualification_distinguishes_ambiguous_phase_from_a_cap_pass():
    a, b = trace("a", "ab", [100, 110]), trace("b", "ba", [100, 110])
    result = assess(a, b, Alignment(0, 2000, -90, 90, "synthetic"), 100, 768)
    assert result.status == "inconclusive"
    assert result.marginal_peaks == (512, 512)
    assert result.joint_peak_bounds == (768, 1024)
    assert (
        assess(
            a, replace(b, run="other"), Alignment(0, 2000, 0, 0, "same"), 100, 768
        ).joint_peak_bounds
        is None
    )
