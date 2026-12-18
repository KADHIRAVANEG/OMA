import json

import pytest

from oma.optical_window_io import replay


def _case():
    def source(name, metric="average_power"):
        return {
            "evidence_id": name,
            "scope": dict(
                metric=metric,
                wavelength_band="synthetic-band",
                service_profile="synthetic-link",
                environment_id="synthetic-conditions",
                launch_plane="tx",
                receive_plane="rx",
            ),
        }

    return {
        "schema": 1,
        "launch": {"dbm": [-2, -1], "source": source("a")},
        "path": {"fixed_db": [0, 0], "slope_db_per_m": [20, 20], "source": source("b")},
        "receiver": {
            "sensitivity_dbm": [-8, -7],
            "overload_dbm": [-4, -3],
            "weak_reserve_db": 0,
            "bright_reserve_db": 0,
            "source": source("c", "modulation_amplitude"),
        },
        "distances_m": ["0.025", "0.15"],
        "nominal_pad_tolerance_db": "0.25",
        "pads": [],
    }


def test_report_withholds_all_numerical_results_on_optical_scope_mismatch():
    report = replay(json.dumps(_case()).encode())
    assert report["scope_issues"] == ("receiver_metric_mismatch",)
    assert report["distances"] is None and report["guaranteed_unpadded_reach"] is None


def test_input_rejects_duplicate_keys_or_float_measurements():
    case = _case()
    raw = json.dumps(case).replace('"schema": 1', '"schema": 1, "schema": 1')
    with pytest.raises(ValueError, match="duplicate field"):
        replay(raw.encode())
    case["distances_m"] = [0.15]
    with pytest.raises(ValueError, match="not JSON float"):
        replay(json.dumps(case).encode())


def test_archived_screen_keeps_short_bright_and_long_weak_distinct(capsys):
    import hashlib
    from pathlib import Path

    from oma.optical_window_io import main

    path = (
        Path(__file__).parents[1]
        / "docs"
        / "research"
        / "fixtures"
        / "optical-window-synthetic.json"
    )
    assert main([str(path)]) == 0
    response = json.loads(capsys.readouterr().out)
    assert response["input_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert response["guaranteed_unpadded_reach"] == {"minimum_m": "3/20", "maximum_m": "1/4"}
    short, start, middle, end, long = response["distances"]
    assert short["unpadded"]["bright_gate"] == "outside_declared_bounds"
    assert start["unpadded"]["bright_margin_db"]["lo"] == "0"
    assert end["unpadded"]["weak_margin_db"]["lo"] == "0"
    assert middle["unpadded"]["overall"] == "within_declared_bounds"
    assert long["unpadded"]["weak_gate"] == "outside_declared_bounds"
    assert short["options"][1]["check"]["overall"] == "within_declared_bounds"
    assert short["options"][2]["check"]["weak_gate"] == "outside_declared_bounds"
