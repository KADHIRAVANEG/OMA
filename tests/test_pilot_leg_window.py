from itertools import product

import pytest

import oma.pilot_leg_window as mod
from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import BlockRecord, Roster


def w(a, b, c, d):
    return mod.Window(Bounds(a, b), Bounds(c, d))


def test_half_open_containment_accounts_for_all_admissible_endpoints():
    slot = MeterInterval(0, 10)
    assert mod.containment(w(0, 1, 9, 10), slot) == "qualified"
    assert mod.containment(w(-1, 0, 9, 10), slot) == "unresolved"
    assert mod.containment(w(-2, -1, 9, 10), slot) == "rejected"
    with pytest.raises(ValueError, match="positive"):
        w(0, 2, 2, 5)


def plan(*, reverse=False, gap=2):
    a, b = MeterInterval(0, 10), MeterInterval(12, 22)
    if reverse:
        a, b = b, a
    return mod.TwoSlots(mod.PlannedBlock("a", MeterInterval(0, 22)), "lab", "clock-1", a, b, gap)


def test_planned_slots_support_both_orders_without_changing_arm_labels():
    assert plan().reference.start_us == 0
    assert plan(reverse=True).reference.start_us == 12
    with pytest.raises(ValueError, match="separation"):
        plan(gap=3)
    with pytest.raises(ValueError, match="outside"):
        mod.TwoSlots(
            mod.PlannedBlock("a", MeterInterval(0, 21)),
            "lab",
            "clock-1",
            MeterInterval(0, 10),
            MeterInterval(12, 22),
            2,
        )


def test_separation_holds_at_equality_but_not_on_an_uncertain_overlap():
    first = w(0, 1, 9, 11)
    assert mod.separation(first, w(13, 13, 19, 20), 2) == ("qualified", Bounds(2, 4))
    assert mod.separation(first, w(10, 12, 19, 20), 2) == ("unresolved", Bounds(-1, 3))
    assert mod.separation(first, w(6, 8, 19, 20), 0) == ("rejected", Bounds(-5, -1))


def test_capture_binding_is_not_roster_order_and_does_not_assume_missing_is_valid():
    r = BlockRecord("a", "lab", "met", ("ref", "cand"), None)
    c = mod.Witness("cand", "clock-1", w(12, 12, 22, 22))
    assert mod.bind(plan(), r, (c,)) == (None, c)
    with pytest.raises(ValueError, match="foreign"):
        mod.bind(plan(), r, (mod.Witness("cand", "clock-2", c.span),))
    with pytest.raises(ValueError, match="duplicate"):
        mod.bind(plan(), r, (c, c))


def test_assessment_keeps_candidate_first_order_and_independent_failure_reasons():
    row = BlockRecord("a", "lab", "met", ("ref", "cand"), Bounds(-2, -1))
    a = mod.Witness("cand", "clock-1", w(0, 0, 9, 10))
    b = mod.Witness("ref", "clock-1", w(12, 13, 21, 22))
    assert mod.assess(plan(reverse=True), row, (b, a)).overall == "qualified"
    assert mod.assess(plan(reverse=True), row, (b,)).overall == "unresolved"
    off = mod.Witness("ref", "clock-1", w(11, 12, 21, 22))
    partial = mod.assess(plan(reverse=True), row, (off, a))
    assert (partial.reference, partial.separation, partial.overall) == (
        "unresolved",
        "unresolved",
        "unresolved",
    )


def test_time_classifiers_match_all_small_endpoint_realizations():
    spans = [w(a, b, c, d) for a, b, c, d in product(range(5), repeat=4) if a <= b < c <= d]
    for s in spans:
        for lo, hi in [(0, 2), (1, 3), (2, 4)]:
            possible = [
                lo <= start and end <= hi
                for start, end in product(
                    range(s.start_us.lower, s.start_us.upper + 1),
                    range(s.end_us.lower, s.end_us.upper + 1),
                )
            ]
            assert mod.containment(s, MeterInterval(lo, hi)) == (
                "qualified" if all(possible) else "unresolved" if any(possible) else "rejected"
            )
        for other in spans:
            gaps = [
                start - end
                for start, end in product(
                    range(other.start_us.lower, other.start_us.upper + 1),
                    range(s.end_us.lower, s.end_us.upper + 1),
                )
            ]
            for minimum in (0, 1, 2):
                flags = [gap >= minimum for gap in gaps]
                assert mod.separation(s, other, minimum) == (
                    "qualified" if all(flags) else "unresolved" if any(flags) else "rejected",
                    Bounds(min(gaps), max(gaps)),
                )


def test_roster_keeps_unobserved_blocks_and_refuses_unlinked_witnesses():
    p = plan()
    roster = Roster("lab", (p.block,))
    assert mod.audit_roster_windows(roster, (p,), (), ()) == {"a": None}
    with pytest.raises(ValueError, match="one two-slot"):
        mod.audit_roster_windows(roster, (), (), ())
    with pytest.raises(ValueError, match="no roster outcome"):
        mod.audit_roster_windows(roster, (p,), (), (mod.Witness("ref", "clock-1", w(0, 0, 5, 5)),))
