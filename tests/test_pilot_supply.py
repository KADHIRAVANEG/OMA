from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.pilot_supply import Leg, SupplyPlane

PLANE = SupplyPlane("supply1", "meter1.element1", "epoch1", "rms-fixed")


def leg(i: int, v: int = 230000, p: int = 8000000) -> Leg:
    t = Bounds(10 * i, 10 * i + 2)
    return Leg(
        str(i), PLANE, t, Bounds(p, p), t, "export-" + str(i), Bounds(v, v), Bounds(50000, 50000)
    )


def test_coextensive_support_and_explicit_missing() -> None:
    first = leg(0)
    assert first.coextensive
    assert not replace(first, supply_evidence=None).coextensive
    assert not replace(first, supply_window_us=Bounds(0, 1)).coextensive
    with pytest.raises(ValueError, match="positive"):
        replace(first, mean_freq_mhz=Bounds(0, 50))
    with pytest.raises(ValueError, match="identity"):
        replace(PLANE, input_id="")
