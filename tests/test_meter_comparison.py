"""Qualify coverage and directional service before ranking synthetic observations."""

import pytest

from oma.meter_comparison import MeteredLeg, compare_metered
from oma.meter_coverage import EnergyBin, MeterInterval
from oma.paired_link import IntegerBounds, Observation


def test_missing_seconds_can_remove_apparent_optical_win():
    window = MeterInterval(0, 600_000_000)
    support = MeterInterval(0, 598_000_000)
    bits = IntegerBounds(480_000_000_000, 480_000_000_000)
    observation = Observation(window.duration_us, bits, bits, True)
    copper = MeteredLeg(
        observation, window, (EnergyBin(support, IntegerBounds(4_784_000_000, 4_784_000_000)),)
    )
    optical = MeteredLeg(
        observation, window, (EnergyBin(support, IntegerBounds(4_772_040_000, 4_772_040_000)),)
    )
    settings = {"minimum_bps": 800_000_000, "tolerance_ppm": 0}
    result = compare_metered(copper, optical, **settings)
    assert result.outcome == "not_comparable"
    assert result.reasons == ("copper_meter_energy_unbounded", "optical_meter_energy_unbounded")
    assert result.copper_pj_per_bit is result.optical_pj_per_bit is None
    gap_power = IntegerBounds(0, 16_000_000)
    bounded = [MeteredLeg(x.observation, x.window, x.bins, gap_power) for x in (copper, optical)]
    assert compare_metered(bounded[0], bounded[1], **settings).outcome == "unresolved"
    with pytest.raises(ValueError, match="nominal traffic duration"):
        MeteredLeg(observation, support, ())
