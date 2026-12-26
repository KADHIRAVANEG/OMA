"""Analytical checks independent of the model's implementation expressions."""

import json
import math
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

import pytest
import yaml

from oma.analysis import break_even, reliability_sweep, run
from oma.config import load
from oma.models import db_to_ratio, evaluate, ns
from oma.topology import Flow, analyze, make_topology

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def electrical():
    return load(ROOT / "scenarios/short-electrical.yaml").links["cpu-gpu"]


@pytest.fixture
def optical():
    return load(ROOT / "scenarios/short-optical.yaml").links["cpu-gpu"]


def test_units():
    assert ns(2e-9) == pytest.approx(2)
    assert db_to_ratio(10) == pytest.approx(0.1)
    assert db_to_ratio(3) == pytest.approx(0.5011872336)


def test_electrical_analytical(electrical):
    link = replace(
        electrical,
        length_m=0.2,
        group_index=2,
        channels=2,
        rate_bps=10e9,
        attenuation_db_per_m=10,
        frequency_hz=4e9,
        reference_frequency_hz=1e9,
        attenuation_exponent=0.5,
        fixed_loss_db=1,
        utilization=0.5,
        protocol_efficiency=0.8,
        si_efficiency=0.9,
        ber=0,
        availability=1,
        active_power_w=2,
        idle_power_w=0.2,
        equalization_power_w=0.1,
    )
    result = evaluate(link)
    # 0.4 / exact vacuum speed, independently calculated numerical reference.
    assert result.propagation_delay_s == pytest.approx(1.3342563807926083e-9)
    assert result.raw_bandwidth_bps == 20e9
    assert result.loss_db == pytest.approx(5)  # 1 + .2 * 10 * sqrt(4)
    assert result.useful_throughput_bps == pytest.approx(7.2e9)
    assert result.total_power_w == pytest.approx(1.2)
    assert result.energy_per_transmitted_bit_j == pytest.approx(1.2 / 9e9)
    assert result.energy_per_useful_bit_j == pytest.approx(1.2 / 7.2e9)


def test_optical_analytical(optical):
    link = replace(
        optical,
        length_m=0.3,
        group_index=1.5,
        attenuation_db_per_m=2,
        coupling_loss_db=3,
        fixed_loss_db=1,
        channels=4,
        rate_bps=25e9,
        tx_latency_s=2e-9,
        rx_latency_s=3e-9,
        ber=0,
        availability=1,
        utilization=1,
        protocol_efficiency=0.9,
    )
    result = evaluate(link)
    assert result.loss_db == pytest.approx(4.6)
    assert result.loss_margin_db == pytest.approx(5.4)
    assert result.propagation_delay_s == pytest.approx(1.5010384283916843e-9)
    assert result.raw_bandwidth_bps == 100e9
    assert result.useful_throughput_bps == 90e9
    # 12000 / 100e9 serialization + 1.501 ns propagation + 5 ns converters.
    assert result.latency_s == pytest.approx(126.50103842839168e-9)
    assert result.total_power_w == pytest.approx(1.7)
    assert result.energy_per_useful_bit_j == pytest.approx(1.7 / 90e9)


def test_error_retransmission_analytical(optical):
    link = replace(
        optical,
        packet_bits=10,
        rate_bps=100,
        channels=1,
        si_efficiency=1,
        protocol_efficiency=1,
        utilization=1,
        availability=1,
        ber=0.1,
        length_m=0,
        tx_latency_s=0,
        rx_latency_s=0,
        retry_overhead_s=0.2,
    )
    result = evaluate(link)
    success = 0.3486784401  # (9/10)^10
    assert result.packet_success_probability == pytest.approx(success)
    assert result.useful_throughput_bps == pytest.approx(100 * success / (1 + 2 * (1 - success)))
    assert result.latency_s == pytest.approx((0.1 + 0.2 * (1 - success)) / success)


@pytest.mark.parametrize(
    "field,value",
    [
        ("length_m", -1),
        ("group_index", 0.5),
        ("rate_bps", 0),
        ("channels", 1.5),
        ("packet_bits", True),
        ("ber", 1.01),
        ("availability", -0.1),
        ("utilization", 2),
        ("active_power_w", 0.1),
        ("length_m", math.nan),
        ("length_m", math.inf),
        ("failed", "false"),
        ("kind", "magic"),
    ],
)
def test_invalid_parameters(electrical, field, value):
    with pytest.raises(ValueError):
        replace(electrical, **{field: value})


def test_idle_outage_and_loss_gate(optical):
    idle = evaluate(replace(optical, utilization=0))
    assert idle.total_power_w == pytest.approx(0.85)
    assert idle.energy_per_useful_bit_j is None
    for link in [
        replace(optical, failed=True),
        replace(optical, ber=1),
        replace(optical, availability=0),
        replace(optical, fixed_loss_db=20),
    ]:
        result = evaluate(link)
        assert result.useful_throughput_bps == 0
        assert result.energy_per_useful_bit_j is None
        assert result.latency_s is None
        json.dumps(asdict(result), allow_nan=False)


@pytest.mark.parametrize(
    "kind,edges", [("point_to_point", 1), ("star", 4), ("ring", 4), ("mesh", 6), ("shared", 4)]
)
def test_topology_routing(kind, edges):
    graph = make_topology(kind, 2 if kind == "point_to_point" else 4)
    assert graph.number_of_edges() == edges
    result = analyze(graph, [Flow("n0", "n1", 20)], 10, 2e-9, 3e-9, [])
    assert result["offered_load_scale"] == 0.5
    assert result["routes"][0]["delivered_bps"] == 10
    hops = 2 if kind in ("star", "shared") else 1
    assert result["routes"][0]["uncongested_latency_s"] == pytest.approx(
        hops * 2e-9 + (hops - 1) * 3e-9
    )


def test_shared_medium_and_failures():
    flows = [Flow("n0", "n1", 10), Flow("n2", "n3", 10)]
    assert analyze(make_topology("star", 4), flows, 10, 0, 1, [])["offered_load_scale"] == 1
    assert analyze(make_topology("shared", 4), flows, 10, 0, 1, [])["offered_load_scale"] == 0.5
    failed = analyze(
        make_topology("point_to_point", 2), [Flow("n0", "n1", 10)], 10, 0, 0, [["n0", "n1"]]
    )
    assert failed["disconnected_flows"] == 1
    assert failed["routes"][0]["delivered_bps"] == 0
    with pytest.raises(ValueError):
        analyze(make_topology("ring", 4), [Flow("n0", "bad", 1)], 10, 0, 0, [])


def test_scenario_validation_and_determinism(tmp_path):
    for path in sorted((ROOT / "scenarios").glob("*.yaml")):
        scenario = load(path)
        assert run(scenario) == run(scenario)
        json.dumps(run(scenario), allow_nan=False)
    data = yaml.safe_load((ROOT / "scenarios/short-optical.yaml").read_text())
    for modification in ("unknown", "missing", "provenance"):
        modified = json.loads(json.dumps(data))
        if modification == "unknown":
            modified["links"]["cpu-gpu"]["parameters"]["magic"] = 1
        elif modification == "missing":
            del modified["links"]["cpu-gpu"]["parameters"]["length_m"]
        else:
            modified["provenance"] = {}
        file = tmp_path / "bad.yaml"
        file.write_text(yaml.safe_dump(modified))
        with pytest.raises(ValueError):
            load(file)


def test_break_even_normalization(electrical, optical):
    result = break_even(electrical, optical)
    assert (
        result["electrical_parameters"]["utilization"]
        == result["optical_parameters"]["utilization"]
    )
    assert result["grid_step_m"] == 0.01
    assert result == break_even(electrical, optical)


def test_cli_exports(tmp_path):
    import sys

    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.cli",
            "run",
            str(ROOT / "scenarios/short-optical.yaml"),
            "--output",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert process.returncode == 0, process.stderr
    result = json.loads((tmp_path / "short-optical.json").read_text())
    assert result["links"][0]["validation_status"] == "simulated_unvalidated"
    assert (tmp_path / "links.csv").is_file()


def test_reject_scenario_filename_traversal(tmp_path):
    data = yaml.safe_load((ROOT / "scenarios/short-optical.yaml").read_text())
    for invalid_name in ("../escape", "/absolute", "nested/file", ""):
        data["name"] = invalid_name
        path = tmp_path / "invalid.yaml"
        path.write_text(yaml.safe_dump(data))
        with pytest.raises(ValueError):
            load(path)


def test_reliability_sensitivity(optical):
    rows = reliability_sweep(optical)
    assert len(rows) == 25
    assert rows[0]["ber"] == pytest.approx(1e-15, abs=1e-25)
    assert rows[-1]["ber"] == pytest.approx(1e-3)
    rates = [row["useful_throughput_bps"] for row in rows]
    assert all(left >= right for left, right in zip(rates, rates[1:], strict=False))


@pytest.mark.parametrize("kind", ["optical", "electrical"])
@pytest.mark.parametrize(
    "budget,available", [(0.29999999999999993, False), (0.3, True), (0.30000000000000004, True)]
)
def test_decimal_linear_loss_boundary(kind, budget, available, electrical, optical):
    link = optical if kind == "optical" else electrical
    link = replace(
        link,
        length_m=0.2,
        attenuation_db_per_m=1,
        frequency_hz=link.reference_frequency_hz,
        fixed_loss_db=0.1,
        coupling_loss_db=0,
        loss_budget_db=budget,
        ber=0,
        availability=1,
        utilization=1,
        failed=False,
    )
    result = evaluate(link)
    assert result.loss_db == 0.3
    assert result.effective_availability == int(available)
    assert (result.useful_throughput_bps > 0) == available
    assert (result.latency_s is not None) == available
    assert (result.loss_margin_db >= 0) == available
    if budget == 0.3:
        assert result.loss_margin_db == 0


@pytest.mark.parametrize("exponent", [0.0, 1.0])
def test_frequency_scaled_linear_loss_boundary(electrical, exponent):
    link = replace(
        electrical,
        length_m=0.1 if exponent == 1 else 0.2,
        attenuation_db_per_m=1,
        frequency_hz=2,
        reference_frequency_hz=1,
        attenuation_exponent=exponent,
        fixed_loss_db=0.1,
        coupling_loss_db=0,
        loss_budget_db=0.3,
        ber=0,
        availability=1,
        failed=False,
    )
    result = evaluate(link)
    assert result.loss_margin_db == 0
    assert result.effective_availability == 1


def test_zero_distributed_loss_does_not_evaluate_irrelevant_frequency_power(electrical):
    link = replace(
        electrical,
        attenuation_db_per_m=0,
        frequency_hz=1e300,
        reference_frequency_hz=1e-300,
        attenuation_exponent=0.5,
        coupling_loss_db=0.2,
        fixed_loss_db=0.1,
        loss_budget_db=0.3,
        availability=1,
    )
    result = evaluate(link)
    assert result.loss_db == 0.3
    assert result.loss_margin_db == 0
    assert result.effective_availability == 1
    json.dumps(asdict(result), allow_nan=False)


def test_positive_exact_excess_cannot_round_to_a_passing_budget(optical):
    link = replace(
        optical,
        fixed_loss_db=0.3,
        coupling_loss_db=0,
        length_m=1e-18,
        attenuation_db_per_m=1,
        loss_budget_db=0.3,
        availability=1,
    )
    result = evaluate(link)
    # Even when both displayed floats coincide, the signed margin retains the excess.
    assert result.loss_db == link.loss_budget_db
    assert result.loss_margin_db == -1e-18
    assert result.effective_availability == 0
    assert result.useful_throughput_bps == 0
