from fractions import Fraction

import pytest

from oma.idle_gating import SleepBudget, evaluate_gap, screen_trace
from oma.paired_link import IntegerBounds


def exact(power=500, reserve=100, transition=100000):
    return SleepBudget(
        IntegerBounds(power, power),
        IntegerBounds(reserve, reserve),
        IntegerBounds(transition, transition),
    )


def test_same_utilization_can_have_different_idle_savings():
    long = screen_trace(4000, (4000,), exact())
    short = screen_trace(4000, (200,) * 20, exact())
    assert long.window_us == short.window_us == 8000
    assert long.active_us == short.active_us == 4000
    assert long.selected_saving_nj == (1850000, 1850000)
    assert Fraction(long.selected_saving_nj[0], long.window_us) == Fraction(925, 4)
    assert short.selected_count == 0
    assert short.selected_saving_nj == (0, 0)
    assert all(gap.net_saving_nj == (-50000, -50000) for gap in short.gaps)


@pytest.mark.parametrize(
    ("duration", "status", "saving"),
    [
        (99, "reserve_unqualified", None),
        (100, "no_positive_saving", (-100000, -100000)),
        (299, "no_positive_saving", (-500, -500)),
        (300, "no_positive_saving", (0, 0)),
        (301, "saving", (500, 500)),
    ],
)
def test_exact_break_even(duration, status, saving):
    result = evaluate_gap(duration, exact())
    assert result.status == status
    assert result.net_saving_nj == saving


def test_uncertainty_can_withhold_a_nominal_win():
    uncertain = SleepBudget(
        IntegerBounds(400, 600), IntegerBounds(80, 120), IntegerBounds(80000, 120000)
    )
    result = evaluate_gap(350, uncertain)
    assert result.net_saving_nj == (-28000, 82000)
    assert result.status == "unresolved"
    assert screen_trace(350, (350,), uncertain).selected_count == 0
    assert evaluate_gap(100, uncertain).status == "reserve_unqualified"


@pytest.mark.parametrize("invalid", [0, -1, True, 1.5])
def test_invalid_duration_is_rejected(invalid):
    with pytest.raises(ValueError):
        evaluate_gap(invalid, exact())


def test_no_idle_gaps_is_zero_savings():
    assert screen_trace(4000, (), exact()).selected_saving_nj == (0, 0)


def test_rectangular_bounds_match_exhaustive_integer_parameter_oracle():
    budget = SleepBudget(IntegerBounds(1, 3), IntegerBounds(2, 4), IntegerBounds(5, 7))
    for gap in range(4, 13):
        all_savings = [
            power * (gap - reserve) - cost
            for power in range(1, 4)
            for reserve in range(2, 5)
            for cost in range(5, 8)
        ]
        assert evaluate_gap(gap, budget).net_saving_nj == (min(all_savings), max(all_savings))
