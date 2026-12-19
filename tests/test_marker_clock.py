from dataclasses import replace
from itertools import product

import pytest

from oma.duplex_phase import Event, Trace, assess
from oma.marker_clock import (
    ClockIdentity,
    EpochPlan,
    Exchange,
    Stamp,
    intersect,
    offset_bounds,
    phase_alignment,
    qualify,
)


def test_stamp_bounds_can_cross_clock_origin():
    assert (Stamp(1, 3).lo, Stamp(1, 3).hi) == (-2, 4)
    with pytest.raises(ValueError, match="integer microseconds"):
        Stamp(1, True)


def test_asymmetric_paths_need_not_share_midpoint():
    assert offset_bounds(*map(Stamp, (1000, 1008, 1012, 1019))) == (-8, 7)
    assert offset_bounds(*(Stamp(t, 1) for t in (1000, 1008, 1012, 1019))) == (-10, 9)


def test_local_order_is_enforced_even_with_uncertain_stamps():
    assert offset_bounds(Stamp(0), Stamp(11, 3), Stamp(9), Stamp(20)) == (-9, 11)
    assert offset_bounds(*map(Stamp, (0, 11, 9, 20))) is None
    assert offset_bounds(*map(Stamp, (6, 5, 5, 4))) is None


def test_bound_matches_feasible_integer_timestamp_assignments():
    for a, b, c, d in product((Stamp(-1), Stamp(1), Stamp(0, 1), Stamp(2, 1)), repeat=4):
        observed = set()
        domains = [range(x.lo, x.hi + 1) for x in (a, b, c, d)]
        for v, w, x, y in product(*domains):
            for shift in range(-5, 6):
                if v <= w + shift <= x + shift <= y:
                    observed.add(shift)
        got = offset_bounds(a, b, c, d)
        assert observed == (set(range(got[0], got[1] + 1)) if got is not None else set())


def exchange(key, stamps):
    return Exchange(
        key,
        ClockIdentity("A", "epoch", "tx/rx-normalized"),
        ClockIdentity("B", "epoch", "tx/rx-normalized"),
        True,
        *map(Stamp, stamps),
    )


def test_marker_clock_metadata_and_verification_are_explicit():
    with pytest.raises(ValueError, match="origin"):
        ClockIdentity("A", "", "rx")
    assert exchange("m", (1, 2, 2, 3)).ordered_boundary_verified is True


def test_markers_from_same_epoch_intersect_without_estimating_delay():
    a = exchange("first", (1000, 1008, 1012, 1019))
    b = exchange("second", (2000, 2011, 2020, 2023))
    assert intersect((a, b), a.clock_a, a.clock_b).interval_us == (-8, 3)
    assert intersect((a, a), a.clock_a, a.clock_b).reasons == ("duplicate_marker_identity",)
    wrong = replace(b, clock_b=replace(b.clock_b, epoch="rebooted"))
    assert intersect((a, wrong), a.clock_a, a.clock_b).interval_us is None
    assert (
        intersect((a, replace(b, ordered_boundary_verified=None)), a.clock_a, a.clock_b).interval_us
        is None
    )


def test_disjoint_causal_bounds_are_inconsistent_not_an_average():
    a = exchange("one", (0, 0, 0, 1))
    b = exchange("two", (10, 0, 0, 11))
    assert intersect((a, b), a.clock_a, a.clock_b).reasons == ("disjoint_offsets",)


def test_bracketing_is_required_but_does_not_prove_fixed_translation():
    p = exchange("p", (1000, 1008, 1012, 1019))
    q = exchange("q", (2000, 2011, 2020, 2023))
    plan = EpochPlan(p.clock_a, p.clock_b, 1100, 1900, 100, True)
    assert qualify(plan, (p, q)).interval_us == (-8, 3)
    assert qualify(replace(plan, fixed_translation_verified=None), (p, q)).reasons == (
        "fixed_translation_unverified",
    )
    assert qualify(replace(plan, max_bracket_us=99), (p, q)).reasons == (
        "no_close_verified_bracket",
    )
    assert qualify(replace(plan, stop_a_us=2001), (p, q)).interval_us is None


def test_causal_marker_bounds_change_strict_edge_decision():
    p = exchange("p", (1000, 1008, 1012, 1019))
    q = exchange("q", (2000, 2011, 2020, 2023))
    plan = EpochPlan(p.clock_a, p.clock_b, 1100, 1900, 100, True)
    alignment = phase_alignment(plan, (p, q))
    assert alignment is not None
    left = Trace("L", "t", "ab", "synthetic", "udp", 1000, 2000, True, (Event("1", 1500, 256),))
    right = Trace("R", "t", "ba", "synthetic", "udp", 1000, 2000, True, (Event("1", 1597, 256),))
    assert assess(left, right, alignment, 100, 256).status == "inconclusive"
    fake = replace(alignment, offset_lo_us=-2, offset_hi_us=2)
    assert assess(left, right, fake, 100, 256).status == "above_cap"
