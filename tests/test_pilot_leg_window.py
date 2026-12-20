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
