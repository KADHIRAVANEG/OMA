"""Synthetic metrology fixtures, not hardware measurements."""

from fractions import Fraction

import pytest

from oma.paired_link import IntegerBounds
from oma.pilot_energy import alignment_envelope, average_power_w


def test_alignment_accounts_for_both_edges_and_rounds_outward():
    nominal = IntegerBounds(100, 110)
    assert alignment_envelope(
        nominal, start_error_us=1, end_error_us=2, peak_power_uw=1_500_000
    ) == IntegerBounds(95, 115)


def test_alignment_bound_can_make_energy_lower_edge_zero():
    assert alignment_envelope(
        IntegerBounds(2, 4), start_error_us=2, end_error_us=0, peak_power_uw=3_000_000
    ) == IntegerBounds(0, 10)


@pytest.mark.parametrize("edge,power", [(-1, 1), (True, 1), (0, 0), (0, True)])
def test_alignment_does_not_accept_invalid_input(edge, power):
    with pytest.raises(ValueError):
        alignment_envelope(
            IntegerBounds(10, 12), start_error_us=edge, end_error_us=0, peak_power_uw=power
        )


def test_average_power_uses_opposing_edges_and_rejects_unbounded_rate():
    power = average_power_w(IntegerBounds(8_000_000, 9_000_000), IntegerBounds(900_000, 1_100_000))
    assert power == (Fraction(80, 11), Fraction(10))
    with pytest.raises(ValueError, match="positive lower bound"):
        average_power_w(IntegerBounds(8, 9), IntegerBounds(0, 1))
