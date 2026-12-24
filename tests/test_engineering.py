import json
import math
from pathlib import Path

import pytest

from oma.engineering import OpticalBudget, report, zero_error_upper_bound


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
    root = Path(__file__).resolve().parents[1]
    design = json.loads((root / "hardware/prototype/design.json").read_text())
    uart = report(design)["uart"]
    # 74 bytes each require start + eight data + stop bits; 64 carry payload.
    duration = (74 * (1 + 8 + 1)) / 250000
    assert uart["serialization_s"] == pytest.approx(duration)
    assert uart["ideal_payload_bps"] == pytest.approx((64 * 8) / duration)


@pytest.mark.parametrize(
    "extra, passes", [(2.899, False), (2.9, True), (4.1, True), (4.101, False)]
)
def test_loss_window_exact_edges(extra, passes):
    budget = OpticalBudget(-16.5, -7.6, -21.6, -9.5, extra, 1)
    assert budget.reference_loss_window() == {
        "min_total_added_loss_db": 2.9,
        "max_total_added_loss_db": 4.1,
        "nonnegative_window_exists": True,
        "assumed_added_loss_meets_window": passes,
    }
    assert budget.margins()["window_closed"] is passes


def test_loss_window_disallows_unavailable_negative_or_incompatible_loss():
    too_dim = OpticalBudget(-35, -25, -30, -10, 0, 1)
    cannot_cover_both_ends = OpticalBudget(-22, -5, -23, -10, 0, 1)
    for budget in (too_dim, cannot_cover_both_ends):
        assert budget.reference_loss_window() == {
            "min_total_added_loss_db": None,
            "max_total_added_loss_db": None,
            "nonnegative_window_exists": False,
            "assumed_added_loss_meets_window": False,
        }
    no_extra_loss_needed = OpticalBudget(-20, -11, -24, -10, 0, 1)
    assert no_extra_loss_needed.reference_loss_window()["min_total_added_loss_db"] == 0


def test_reference_window_pass_is_not_a0_drive_qualification():
    root = Path(__file__).resolve().parents[1]
    design = json.loads((root / "hardware/prototype/design.json").read_text())
    a0 = report(design)
    assert a0["optical_reference_budget"]["overload_reserve_db"] == -2.4
    assert a0["led_resistor_screen"]["min_a"] == pytest.approx(0.04164, rel=0.001)
    assert a0["led_resistor_screen"]["max_a"] == pytest.approx(0.07843, rel=0.001)
    design["optical"]["assumed_extra_loss_db"] = 3.5
    what_if = report(design)
    assert what_if["optical_reference_budget"]["window_closed"] is True
    assert what_if["optical_drive_evidence_gate"]["datasheet_drive_range_qualified"] is False
    assert what_if["optical_drive_evidence_gate"]["optical_power_window_qualified"] is False
    assert any("60-mA optical guarantees" in item for item in what_if["release_blockers"])
