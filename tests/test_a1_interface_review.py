import json
import runpy
from pathlib import Path

import pytest

DIRECTORY = Path(__file__).resolve().parents[1] / "hardware/prototype/a1"
check = runpy.run_path(str(DIRECTORY / "check_review.py"))["check"]


def register():
    return json.loads((DIRECTORY / "interface-review.json").read_text())


def test_a1_reference_is_a_symbolic_review_not_release():
    result = check(register())
    assert result["connected_component_pins"] == 59
    assert result["reference_dc_margin_db"] == {"bright": 4.0, "weak": 13.0}
    assert result["dc_current_screen_ma"] == pytest.approx([1.946, 14.385], abs=0.01)
    assert result["dc_current_screen_crosses_below_vf_specification"] is True
    assert result["rx_to_buffer_static_margin_v"] == {"low": 0.4, "high": 0.5}
    assert result["release_ready"] is False
    assert len(result["open_gates"]) == 6


@pytest.mark.parametrize("field", ["hardware_tested", "release_ready"])
def test_a1_review_cannot_self_promote(field):
    data = register()
    data[field] = True
    with pytest.raises(ValueError, match="cannot promote"):
        check(data)


def test_a1_review_rejects_omitted_hold():
    data = register()
    del data["gates"]["optical_dynamic_budget"]
    with pytest.raises(ValueError, match="gates"):
        check(data)


def test_a1_review_rejects_pin_swap_even_if_inventory_has_no_duplicates():
    data = register()
    data["nets"]["LOCAL_3V3"].remove("U1.1")
    data["nets"]["SIGNAL_GND"].remove("U1.7")
    data["nets"]["LOCAL_3V3"].append("U1.7")
    data["nets"]["SIGNAL_GND"].append("U1.1")
    with pytest.raises(ValueError, match="net group"):
        check(data)


def test_a1_review_rejects_peaking_population_change():
    data = register()
    data["default_dnp"].remove("C1")
    with pytest.raises(ValueError, match="peaking"):
        check(data)
