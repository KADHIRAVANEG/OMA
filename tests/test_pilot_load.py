from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.pilot_load import Observation, Setup

SETUP = Setup(
    "fiber pair 1", "1G fixed", "pacing A", "fixed split", "both switch inputs", "epoch 1"
)


def point(i: int, rate: Bounds, power: Bounds) -> Observation:
    return Observation(str(i), SETUP, Bounds(10 * i, 10 * i + 5), rate, power, True)


def test_contract() -> None:
    valid = point(0, Bounds(0, 0), Bounds(7, 8))
    with pytest.raises(ValueError, match="labels"):
        replace(SETUP, pacing=" ")
    with pytest.raises(ValueError, match="qualification"):
        replace(valid, capture="")
    with pytest.raises(ValueError, match="nonnegative"):
        replace(valid, rate_bps=Bounds(-1, 0))
    with pytest.raises(ValueError, match="duration"):
        replace(valid, window_us=Bounds(3, 3))
