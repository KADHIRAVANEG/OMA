from dataclasses import replace
from fractions import Fraction

import pytest

from oma.pilot_run_sheet import RunPlan, draft, planned_moments

S = 1_000_000


def planned():
    return RunPlan("example", 1, "copper", 30 * S, 45 * S, 15 * S, 25 * S, 10 * S, 30 * S, 480 * S)


def test_schedulable_pair_preserves_order_ids_and_two_long_swap_guards():
    plan = planned()
    rows = draft(plan)
    assert [r.medium for r in rows] == [
        "copper",
        "fiber",
        "fiber",
        "copper",
        "fiber",
        "copper",
        "copper",
        "fiber",
    ]
    assert len({row.run_id for row in rows}) == 8
    assert [r.planned_start_us // S for r in rows] == [45, 100, 140, 195, 255, 310, 350, 405]
    assert rows[-1].planned_end_us == plan.required_us == 435 * S
    assert draft(replace(plan, first="fiber"))[0].medium == "fiber"


def test_mirror_has_exact_zero_planned_linear_bias_and_opposite_curvature():
    a, b = planned_moments(draft(planned()))
    assert (a[1], b[1]) == (0, 0)
    assert a[2] == -b[2] == -Fraction(209, 144)


def test_late_last_window_creates_imbalance_even_in_right_order():
    rows = draft(planned())
    raw = rows[3]
    late = replace(
        raw,
        planned_start_us=raw.planned_start_us + 5 * S,
        planned_end_us=raw.planned_end_us + 5 * S,
    )
    assert planned_moments((*rows[:3], late, *rows[4:]))[0][1] == -Fraction(1, 24)


def test_booking_cut_never_emits_unpaired_prefix_of_roster():
    plan = planned()
    assert len(draft(replace(plan, session_limit_us=435 * S))) == 8
    with pytest.raises(ValueError, match="complete planned roster needs 435000000"):
        draft(replace(plan, session_limit_us=435 * S - 1))
    with pytest.raises(ValueError, match="between-block"):
        replace(plan, between_blocks_us=24 * S)


@pytest.mark.parametrize("bad", ["../run", "=SHELL", "-b001", "_marker", " space", ""])
def test_prefix_cannot_escape_capture_naming_or_be_spreadsheet_formula(bad):
    with pytest.raises(ValueError, match="run prefix"):
        replace(planned(), run_prefix=bad)
