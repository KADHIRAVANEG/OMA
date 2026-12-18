"""Continuity rules do not infer energy from missing host polls."""

from dataclasses import replace
from fractions import Fraction

import pytest

from oma.meter_counter import CounterReading, counter_energy, rounded_wh_bounds
from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds


def test_meter_owned_counter_does_not_require_intermediate_host_reads():
    before = CounterReading(0, "a", "same", IntegerBounds(100, 110))
    after = CounterReading(10, "a", "same", IntegerBounds(180, 195))
    window = MeterInterval(0, 10)
    assert counter_energy(window, before, after, continuous=True) == IntegerBounds(70, 95)
    with pytest.raises(ValueError, match="independently established"):
        counter_energy(window, before, after, continuous=False)
    for end, reason in (
        (replace(after, epoch="reset"), "epoch changed"),
        (replace(after, channel="b"), "channel"),
        (replace(after, timestamp_us=11), "boundaries"),
        (replace(after, total_uj=IntegerBounds(0, 99)), "decreased"),
    ):
        with pytest.raises(ValueError, match=reason):
            counter_energy(window, before, end, continuous=True)


def test_rounding_envelope_is_half_an_increment_per_counter_reading():
    resolution = Fraction(1, 100)
    assert rounded_wh_bounds(Fraction(0), increment_wh=resolution) == IntegerBounds(0, 18_000_000)
    assert rounded_wh_bounds(Fraction(1), increment_wh=resolution) == (
        IntegerBounds(3_582_000_000, 3_618_000_000)
    )
    with pytest.raises(ValueError, match="increment grid"):
        rounded_wh_bounds(Fraction(1, 1000), increment_wh=resolution)
