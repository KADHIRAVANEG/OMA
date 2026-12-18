from fractions import Fraction

from oma.paired_link import IntegerBounds as Bounds
from oma.pilot_reconnect import PowerChange, reconnect_power_change


def test_reconnect_uses_each_duration_and_bounds_signed_and_absolute_changes():
    assert reconnect_power_change(
        Bounds(790, 810), Bounds(100, 100), Bounds(1600, 1630), Bounds(200, 200)
    ) == PowerChange(Fraction(-100), Fraction(250), Fraction(0), Fraction(250))


def test_reconnect_negative_direction_reflects_to_absolute_floor():
    assert reconnect_power_change(
        Bounds(800, 810), Bounds(100, 100), Bounds(760, 770), Bounds(100, 100)
    ) == PowerChange(Fraction(-500), Fraction(-300), Fraction(300), Fraction(500))


def test_duration_bounds_are_not_replaced_with_the_midpoint():
    change = reconnect_power_change(Bounds(9, 9), Bounds(2, 3), Bounds(12, 12), Bounds(3, 4))
    assert change == PowerChange(Fraction(-1500), Fraction(1000), Fraction(0), Fraction(1500))
