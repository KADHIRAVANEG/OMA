"""Independent arithmetic, screening and reproducibility checks for matched links."""

import json
import sys
from pathlib import Path

import pytest

from oma.matched_link import Bounds, Medium, evaluate, main, run, strict_negative_domain


def medium(
    idle: tuple[float, float],
    increment: tuple[float, float],
    loss: tuple[float, float] = (2, 3),
) -> Medium:
    return Medium(
        idle_w=Bounds(*idle),
        incremental_full_load_w=Bounds(*increment),
        fixed_loss_db=Bounds(*loss),
        loss_per_m_db=Bounds(0, 0),
        allowed_loss_db=Bounds(3, 4),
        effective_index=Bounds(1.5, 1.5),
        endpoint_latency_ns=Bounds(6, 8),
    )


def test_matched_two_direction_rate_power_and_frame_latency():
    electrical = medium((0.2, 0.25), (0.8, 0.9))
    optical = medium((0.4, 0.45), (0.2, 0.3))
    result = evaluate(electrical, optical, 0.15, 0.5, 0.9, 12000)
    cu = result["copper"]
    assert cu["useful_ceiling_aggregate_bps"] == pytest.approx(28.8e9)
    assert cu["provisioned_power_w"]["lo"] == pytest.approx(0.6)
    assert cu["energy_per_useful_bit_pj"]["lo"] == pytest.approx(0.6e12 / 28.8e9)
    expected_latency = 12000e9 / 32e9 + 0.15 * 1.5e9 / 299_792_458 + 6
    assert cu["one_way_frame_latency_ns"]["lo"] == pytest.approx(expected_latency)
    assert cu["budget_status"] == "within_budget"  # boundary margin exactly 0


@pytest.mark.parametrize("loss,status", [((3, 5), "uncertain"), ((5, 6), "over_budget")])
def test_gate_suppresses_comparison(loss, status):
    copper = medium((0.2, 0.25), (0.8, 0.9), loss=loss)
    optical = medium((0.4, 0.45), (0.2, 0.3))
    r = evaluate(copper, optical, 0.15, 1, 0.9, 12000)
    assert r["copper"]["budget_status"] == status
    assert r["copper"]["energy_per_useful_bit_pj"] is None
    assert r["comparison"] == "not_comparable"
    assert r["strict_advantage_utilization_domains"] is None


def test_no_energy_or_observed_latency_at_idle():
    m = medium((0.2, 0.25), (0.8, 0.9))
    r = evaluate(m, m, 0.15, 0, 0.9, 12000)
    assert r["copper"]["provisioned_power_w"] == {"lo": 0.2, "hi": 0.25}
    assert r["copper"]["useful_ceiling_aggregate_bps"] == 0
    assert r["copper"]["one_way_frame_latency_ns"] is None
    assert r["copper"]["energy_per_useful_bit_pj"] is None
    assert r["optical_minus_copper_power_w"] is None


def test_crossover_ranges_and_ties():
    copper = medium((0.25, 0.25), (1, 1))
    optical = medium((0.5, 0.5), (0.5, 0.5))
    tie = evaluate(copper, optical, 0.1, 0.5, 1, 1)
    assert tie["comparison"] == "equal_throughout_bounds"
    advantages = tie["strict_advantage_utilization_domains"]
    assert advantages["optical_lower"] == {
        "lower": 0.5,
        "upper": 1,
        "include_lower": False,
        "include_upper": True,
    }
    assert advantages["copper_lower"] == {
        "lower": 0,
        "upper": 0.5,
        "include_lower": False,
        "include_upper": False,
    }
    assert strict_negative_domain(-1, 1)["include_upper"] is False
    assert strict_negative_domain(1, -1) is None
    assert strict_negative_domain(0, 0) is None
    assert strict_negative_domain(-1, 0)["include_upper"] is True


def test_example_is_reproducible_and_exercises_gates():
    path = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    config = json.loads(path.read_text())
    report = run(config)
    assert report == run(config)
    assert len(report["cases"]) == 20
    assert report["classification"] == "hypothetical_sensitivity"
    at_15_cm = [row for row in report["cases"] if row["distance_m"] == 0.15]
    assert at_15_cm[1]["comparison"] == "copper_lower_throughout_bounds"
    assert at_15_cm[2]["comparison"] == "no_strict_advantage_throughout_bounds"
    assert at_15_cm[3]["comparison"] == "optical_lower_throughout_bounds"
    assert report["cases"][-1]["copper"]["budget_status"] == "over_budget"
    with pytest.raises(ValueError, match="only hypothetical"):
        run({**config, "classification": "measured"})
    with pytest.raises(ValueError, match="numeric"):
        run({**config, "utilization": [True]})
    with pytest.raises(ValueError, match="positive integer"):
        run({**config, "frame_bits": 1.5})
    with pytest.raises(ValueError, match="finite"):
        run({**config, "distance_m": [float("nan")]})


def test_example_decimal_boundaries():
    path = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    config = json.loads(path.read_text())
    config["distance_m"] = [0.15]
    config["utilization"] = [0.199, 0.20, 0.201, 0.549, 0.55, 0.551]
    rows = run(config)["cases"]
    undecided = "no_strict_advantage_throughout_bounds"
    assert [row["comparison"] for row in rows] == [
        "copper_lower_throughout_bounds",
        undecided,
        undecided,
        undecided,
        undecided,
        "optical_lower_throughout_bounds",
    ]
    assert rows[1]["optical_minus_copper_power_w"]["lo"] == 0
    assert rows[4]["optical_minus_copper_power_w"]["hi"] == 0
    assert rows[1]["strict_advantage_utilization_domains"]["copper_lower"] == {
        "lower": 0,
        "upper": 0.20,
        "include_lower": False,
        "include_upper": False,
    }
    assert rows[4]["strict_advantage_utilization_domains"]["optical_lower"] == {
        "lower": 0.55,
        "upper": 1,
        "include_lower": False,
        "include_upper": True,
    }
    gate_rows = run({**config, "distance_m": [0.2596, 0.260], "utilization": [1]})["cases"]
    assert [row["copper"]["budget_status"] for row in gate_rows] == [
        "within_budget",
        "uncertain",
    ]
    assert gate_rows[1]["strict_advantage_utilization_domains"] is None


@pytest.mark.parametrize("alias", ["same", "symlink", "hardlink"])
def test_cli_preserves_input_when_output_aliases_it(tmp_path, monkeypatch, capsys, alias):
    config = tmp_path / "input.json"
    data = (
        Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    ).read_bytes()
    config.write_bytes(data)
    output = config if alias == "same" else tmp_path / "output.json"
    if alias == "symlink":
        output.symlink_to(config.name)
    elif alias == "hardlink":
        output.hardlink_to(config)
    monkeypatch.setattr(sys, "argv", ["matched-link", str(config), "--output", str(output)])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    assert "output must not refer to the input configuration" in capsys.readouterr().err
    assert config.read_bytes() == output.read_bytes() == data


def test_cli_can_replace_a_distinct_report(tmp_path, monkeypatch):
    config = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    output = tmp_path / "output.json"
    output.write_text("old report", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["matched-link", str(config), "--output", str(output)])

    main()

    assert len(json.loads(output.read_text(encoding="utf-8"))["cases"]) == 20


@pytest.mark.parametrize(
    "key,first_value",
    [("classification", '"measured"'), ("idle_w", "[999, 999]")],
)
def test_cli_rejects_duplicate_config_keys(tmp_path, monkeypatch, capsys, key, first_value):
    original = (
        Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    ).read_text(encoding="utf-8")
    label = f'"{key}":'
    config = tmp_path / "input.json"
    config.write_text(
        original.replace(label, f"{label} {first_value}, {label}", 1), encoding="utf-8"
    )
    output = tmp_path / "output.json"
    output.write_bytes(b"existing report")
    monkeypatch.setattr(sys, "argv", ["matched-link", str(config), "--output", str(output)])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    assert f"duplicate configuration key: {key!r}" in capsys.readouterr().err
    assert output.read_bytes() == b"existing report"


def test_cli_preserves_existing_report_if_replace_fails(tmp_path, monkeypatch, capsys):
    config = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    output = tmp_path / "output.json"
    output.write_bytes(b"existing report")
    monkeypatch.setattr(sys, "argv", ["matched-link", str(config), "--output", str(output)])

    def fail_replace(temporary, target):
        assert temporary.parent == output.parent
        assert target == output
        assert len(json.loads(temporary.read_text(encoding="utf-8"))["cases"]) == 20
        assert target.read_bytes() == b"existing report"
        raise OSError("replace failed")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    assert "replace failed" in capsys.readouterr().err
    assert output.read_bytes() == b"existing report"
    assert list(tmp_path.iterdir()) == [output]


@pytest.mark.parametrize("existing_target", [False, True])
def test_cli_refuses_symbolic_report_destination(tmp_path, monkeypatch, capsys, existing_target):
    config = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    target = tmp_path / "target.json"
    if existing_target:
        target.write_bytes(b"unchanged")
    output = tmp_path / "output.json"
    output.symlink_to(target.name)
    monkeypatch.setattr(sys, "argv", ["matched-link", str(config), "--output", str(output)])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    assert "output must not be a symbolic link" in capsys.readouterr().err
    assert output.is_symlink()
    if existing_target:
        assert target.read_bytes() == b"unchanged"
    else:
        assert not target.exists()


@pytest.mark.parametrize(
    "fixed,distance,allowed,expected_margin,status",
    [
        ((0.1, 0.1), 0.2, 0.3, (0.0, 0.0), "within_budget"),
        ((0.1, 0.2), 0.2, 0.3, (-0.1, 0.0), "uncertain"),
        ((0.1, 0.1), 0.7, 0.7999999999999999, (-1e-16, -1e-16), "over_budget"),
    ],
)
def test_decimal_loss_budget_boundaries(fixed, distance, allowed, expected_margin, status):
    copper = Medium(
        idle_w=Bounds(0.2, 0.2),
        incremental_full_load_w=Bounds(0.8, 0.8),
        fixed_loss_db=Bounds(*fixed),
        loss_per_m_db=Bounds(1, 1),
        allowed_loss_db=Bounds(allowed, allowed),
        effective_index=Bounds(1.5, 1.5),
        endpoint_latency_ns=Bounds(6, 8),
    )
    optical = medium((0.4, 0.45), (0.2, 0.3))
    row = evaluate(copper, optical, distance, 1, 0.9, 12000)
    assert row["copper"]["budget_status"] == status
    actual = row["copper"]["loss_margin_db"]
    for key, expected in zip(("lo", "hi"), expected_margin, strict=True):
        assert (actual[key] > 0, actual[key] < 0) == (expected > 0, expected < 0)
        assert actual[key] == pytest.approx(expected, rel=1e-12, abs=0)
    assert (row["strict_advantage_utilization_domains"] is not None) == (status == "within_budget")
