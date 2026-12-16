import math

import pytest

from oma.engineering import OpticalBudget, zero_error_upper_bound


def test_checks_both_sensitivity_and_overload():
    result = OpticalBudget(-16.5, -7.6, -21.6, -9.5, 0.5, 1).margins()
    assert result["received_min_dbm"] == pytest.approx(-17)
    assert result["sensitivity_margin_db"] == pytest.approx(4.6)
    assert result["overload_margin_db"] == pytest.approx(-1.4)
    assert result["window_closed"] is False
    assert OpticalBudget(-16.5, -7.6, -21.6, -9.5, 3, 1).margins()["window_closed"] is True


def test_statistical_limit_is_not_zero_when_observed_errors_are_zero():
    assert zero_error_upper_bound(1) == pytest.approx(0.95)
    assert zero_error_upper_bound(3_000_000) == pytest.approx(9.985769258e-7)
    assert zero_error_upper_bound(3_000_000_000) < 1e-9
    assert zero_error_upper_bound(1000) > zero_error_upper_bound(1000000)


@pytest.mark.parametrize("bits,confidence", [(0, 0.95), (-1, 0.95), (True, 0.95), (10, 1), (10, 0)])
def test_invalid_statistics(bits, confidence):
    with pytest.raises(ValueError):
        zero_error_upper_bound(bits, confidence)


def test_invalid_budget():
    with pytest.raises(ValueError):
        OpticalBudget(0, -1, -20, -10, 0, 1)
    with pytest.raises(ValueError):
        OpticalBudget(-20, -10, -30, -5, -1, 1)
    with pytest.raises(ValueError):
        OpticalBudget(-20, math.nan, -30, -5, 0, 1)


def test_prototype_uart_calculation_matches_independent_serial_accounting():
    import json
    from pathlib import Path

    from oma.engineering import report

    root = Path(__file__).resolve().parents[1]
    design = json.loads((root / "hardware/prototype/design.json").read_text())
    uart = report(design)["uart"]
    # 74 bytes each require start + eight data + stop bits; 64 carry payload.
    duration = (74 * (1 + 8 + 1)) / 250000
    assert uart["serialization_s"] == pytest.approx(duration)
    assert uart["ideal_payload_bps"] == pytest.approx((64 * 8) / duration)
