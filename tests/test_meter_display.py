from fractions import Fraction

import pytest

from oma.meter_display import reading_bounds
from oma.paired_link import IntegerBounds


def test_display_bounds_are_identical_across_explicit_energy_units():
    expected = IntegerBounds(4_426_200_000, 4_429_800_000)
    for raw, step, unit in (
        ("1.230", "0.001", "Wh"),
        ("1230", "1", "mWh"),
        ("0.001230", "0.000001", "kWh"),
    ):
        assert (
            reading_bounds(
                Fraction(raw), increment=Fraction(step), unit=unit, quantization="nearest"
            )
            == expected
        )


def test_rounding_convention_changes_asymmetric_indication_bounds():
    assert reading_bounds(
        Fraction(2), increment=Fraction(1), unit="mWh", quantization="truncate"
    ) == IntegerBounds(7_200_000, 10_800_000)
    assert reading_bounds(
        Fraction(0), increment=Fraction(1), unit="mWh", quantization="nearest"
    ) == IntegerBounds(0, 1_800_000)


@pytest.mark.parametrize(
    ("reading", "step", "unit", "mode"),
    [
        (0, 1, "W", "truncate"),
        (1, 2, "Wh", "truncate"),
        (1, 1, "Wh", "unknown"),
        (-1, 1, "Wh", "truncate"),
        (1, 0, "Wh", "nearest"),
    ],
)
def test_unknown_units_conventions_and_off_grid_numbers_rejected(reading, step, unit, mode):
    with pytest.raises(ValueError):
        reading_bounds(Fraction(reading), increment=Fraction(step), unit=unit, quantization=mode)
