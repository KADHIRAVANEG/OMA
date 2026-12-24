"""Independent KCL checks and conditional margin controls."""

from fractions import Fraction as F
from itertools import product

import pytest

from oma.a1_dual_window import SenseDivider, candidate, window_report


@pytest.mark.parametrize("top", [86600, 93100, 53600, 58298])
def test_threshold_extrema_against_independent_node_solution(top):
    divider = SenseDivider(top)
    low, high = divider.threshold_v()
    found_min, found_max = False, False
    for t, b, current, ref in product(
        (F(top) * F(".9975"), F(top), F(top) * F("1.0025")),
        (F(9975), F(10000), F(10025)),
        (-F(".0000001"), F(0), F(".0000001")),
        (F(".4975"), F(".5"), F(".5025")),
    ):

        def node(rail, t=t, b=b, current=current):
            return (rail / t - current) / (1 / t + 1 / b)

        assert node(low) <= ref <= node(high)
        found_min |= node(low) == ref
        found_max |= node(high) == ref
    assert found_min and found_max


def test_candidate_static_only_and_adverse_cases():
    result = candidate()
    for item in (result["a5"], result["rx3v3"]):
        assert item["static_trip_guarded"]
        assert item["assumed_range_inside_all_thresholds"]
        assert not item["hardware_validated"]
    assert float(result["rx3v3"]["uv_threshold_v"][1]) == pytest.approx(3.2147741519)
    assert float(result["rx3v3"]["ov_threshold_v"][0]) == pytest.approx(3.3775448107)
    assert float(result["rx3v3"]["divider_draw_max_a"]) < 0.00011
    # 1% total resistors and an overly high leakage budget are not equivalent
    # to the conditional precision design.
    for tol, current in [(F(".01"), F(".0000001")), (F(".0025"), F(".000001"))]:
        item = window_report(
            SenseDivider(53600, total_tolerance=tol, current_bound_a=current),
            SenseDivider(58298, total_tolerance=tol, current_bound_a=current),
            allowed_min_v=F("3.135"),
            allowed_max_v=F("3.465"),
            assumed_min_v=F("3.216550908"),
            assumed_max_v=F("3.339397092"),
        )
        assert not (item["static_trip_guarded"] and item["assumed_range_inside_all_thresholds"])


@pytest.mark.parametrize(
    "params",
    [{"top_ohm": True}, {"bottom_ohm": 0}, {"total_tolerance": F(1)}, {"current_bound_a": -F(1)}],
)
def test_invalid_inputs(params):
    with pytest.raises(ValueError):
        SenseDivider(**({"top_ohm": 53600} | params))
