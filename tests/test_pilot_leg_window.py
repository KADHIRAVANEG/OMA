import pytest

import oma.pilot_leg_window as mod
from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval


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
