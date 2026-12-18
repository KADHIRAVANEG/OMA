"""Synthetic practical-effect and uncertainty controls."""

from fractions import Fraction

import pytest

from oma.energy_margin import EnergyBounds, candidate_ratio


def test_ratio_uses_opposing_corners_and_keeps_exact_fraction():
    assert candidate_ratio(EnergyBounds(90, 110), EnergyBounds(84, 96)) == (
        Fraction(42, 55),
        Fraction(16, 15),
    )
    for a, b in ((0, 1), (True, 2), (1, 0.8), (2, 1)):
        with pytest.raises(ValueError, match="energy bounds"):
            EnergyBounds(a, b)
