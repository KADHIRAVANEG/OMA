"""Independent corner-enumeration check of the exported paper-study quantities.

No model helpers are imported. Use the public source entry point for the
observed report and exact decimal input literals for the reference arithmetic.
"""

import json
import os
import subprocess
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "benchmarks/matched-link-hypothetical.json"
RATE = 32_000_000_000
LIGHT_SPEED = 299_792_458


def corners(declaration):
    keys = tuple(declaration)
    return [
        dict(zip(keys, values, strict=True))
        for values in product(*(declaration[key] for key in keys))
    ]


def bounds(values):
    return min(values), max(values)


def assert_display(actual, expected):
    assert set(actual) == {"lo", "hi"}
    assert (actual["lo"], actual["hi"]) == pytest.approx(
        tuple(float(v) for v in expected), rel=1e-13, abs=1e-12
    )


def power_lines(declaration):
    return list(product(declaration["idle_w"], declaration["incremental_full_load_w"]))


def strict_domain(left, right):
    """Intersect the strict inequality for every individual corner pair."""
    lo, hi, upper_closed = Fraction(0), Fraction(1), True
    for (p, q), (r, s) in product(left, right):
        a, b = p - r, q - s
        if b == 0:
            if a >= 0:
                return None
            continue
        root = -a / b
        if b < 0:
            lo = max(lo, root)
        elif root <= hi:
            hi = root
            upper_closed = False
    # All lower boundaries, including u=0, are open.
    if lo >= hi:
        return None
    return lo, hi, upper_closed


def assert_domain(observed, expected):
    if expected is None:
        assert observed is None
        return
    assert observed is not None
    lo, hi, closed = expected
    for name, endpoint in (("lower", lo), ("upper", hi)):
        exact = observed.get(f"{name}_exact")
        actual = Fraction(exact) if exact is not None else Fraction(str(observed[name]))
        assert actual == endpoint
    assert observed["include_lower"] is False
    assert observed["include_upper"] is closed


def verify_report(config_bytes, report):
    spec = json.loads(config_bytes, parse_float=Fraction, parse_int=Fraction)
    assert report["classification"] == "hypothetical_sensitivity"
    assert report["direction_rate_bps"] == RATE
    assert report["directions"] == 2
    assert report["assumptions"] == json.loads(config_bytes)
    grid = list(product(spec["distance_m"], spec["utilization"]))
    assert len(report["cases"]) == len(grid)
    for row, (distance, u) in zip(report["cases"], grid, strict=True):
        assert Fraction(str(row["distance_m"])) == distance
        assert Fraction(str(row["utilization_per_direction"])) == u
        qualified, powers = {}, {}
        useful = 2 * RATE * u * spec["payload_fraction"]
        for medium in ("copper", "optical"):
            # Enumerate every joint endpoint selection rather than summing
            # model-computed interval endpoints or reusing its gate function.
            observations = corners(spec[medium])
            margins = [
                c["allowed_loss_db"] - c["fixed_loss_db"] - distance * c["loss_per_m_db"]
                for c in observations
            ]
            watts = [c["idle_w"] + u * c["incremental_full_load_w"] for c in observations]
            latencies = [
                (spec["frame_bits"] / RATE + distance * c["effective_index"] / LIGHT_SPEED) * 10**9
                + c["endpoint_latency_ns"]
                for c in observations
            ]
            status = (
                "within_budget"
                if all(v >= 0 for v in margins)
                else "over_budget"
                if all(v < 0 for v in margins)
                else "uncertain"
            )
            actual = row[medium]
            assert actual["budget_status"] == status
            assert_display(actual["loss_margin_db"], bounds(margins))
            assert_display(actual["provisioned_power_w"], bounds(watts))
            qualified[medium] = status == "within_budget"
            powers[medium] = set(watts)
            if not qualified[medium]:
                assert actual["useful_ceiling_aggregate_bps"] is None
            else:
                assert actual["useful_ceiling_aggregate_bps"] == pytest.approx(
                    float(useful), rel=1e-13, abs=1e-12
                )
            if qualified[medium] and useful > 0:
                assert_display(actual["one_way_frame_latency_ns"], bounds(latencies))
                assert_display(
                    actual["energy_per_useful_bit_pj"], bounds([w * 10**12 / useful for w in watts])
                )
            else:
                assert actual["one_way_frame_latency_ns"] is None
                assert actual["energy_per_useful_bit_pj"] is None

        comparable = all(qualified.values())
        domains = row["strict_advantage_utilization_domains"]
        if comparable:
            optical, copper = power_lines(spec["optical"]), power_lines(spec["copper"])
            assert_domain(domains["optical_lower"], strict_domain(optical, copper))
            assert_domain(domains["copper_lower"], strict_domain(copper, optical))
        else:
            assert domains is None
        if not comparable or useful == 0:
            assert row["comparison"] == "not_comparable"
            assert row["optical_minus_copper_power_w"] is None
            continue

        deltas = [o - c for o, c in product(powers["optical"], powers["copper"])]
        comparison = (
            "optical_lower_throughout_bounds"
            if all(v < 0 for v in deltas)
            else "copper_lower_throughout_bounds"
            if all(v > 0 for v in deltas)
            else "equal_throughout_bounds"
            if all(v == 0 for v in deltas)
            else "no_strict_advantage_throughout_bounds"
        )
        assert row["comparison"] == comparison
        assert_display(row["optical_minus_copper_power_w"], bounds(deltas))


def observe(config, tmp_path):
    path = tmp_path / "input.json"
    path.write_bytes(config)
    output = tmp_path / "report.json"
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-S",
            "-P",
            "-m",
            "oma.matched_link",
            str(path),
            "--output",
            str(output),
        ],
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
        capture_output=True,
    )
    return json.loads(output.read_bytes())


@pytest.mark.parametrize("variant", ["baseline", "optical-idle", "copper-fixed-loss"])
def test_absolute_numeric_quantities_and_domains_against_independent_corners(variant, tmp_path):
    config = json.loads(FIXTURE.read_bytes())
    if variant == "optical-idle":
        config["optical"]["idle_w"] = [0.51, 0.56]
    elif variant == "copper-fixed-loss":
        config["copper"]["fixed_loss_db"] = [5.5, 6.5]
    config_bytes = json.dumps(config).encode()
    verify_report(config_bytes, observe(config_bytes, tmp_path))


@pytest.mark.parametrize("defect", ["aggregate-serialization", "budget-gate", "energy-units"])
def test_independent_oracle_refuses_changed_numeric_evidence(defect, tmp_path):
    config = FIXTURE.read_bytes()
    report = observe(config, tmp_path)
    if defect == "aggregate-serialization":
        # 12,000 bits / 32 Gb/s = 375 ns; dividing by duplex aggregate
        # would incorrectly remove 187.5 ns from this one-way latency.
        for key in ("lo", "hi"):
            report["cases"][1]["copper"]["one_way_frame_latency_ns"][key] -= 187.5
    elif defect == "budget-gate":
        # 35 cm copper is uncertain, not qualified even if some corners pass.
        report["cases"][13]["copper"]["useful_ceiling_aggregate_bps"] = 5.76e9
    else:
        report["cases"][1]["optical"]["energy_per_useful_bit_pj"]["hi"] *= 1000
    with pytest.raises(AssertionError):
        verify_report(config, report)
