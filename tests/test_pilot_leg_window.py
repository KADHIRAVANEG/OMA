import pytest

import oma.pilot_leg_window as mod
from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import BlockRecord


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
