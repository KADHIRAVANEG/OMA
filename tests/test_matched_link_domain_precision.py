"""Exact domain boundaries must remain interpretable at display precision."""

import json
from fractions import Fraction
from pathlib import Path

import pytest

from oma.matched_link import run, strict_negative_domain


def boundary(domain, key):
    exact = domain.get(f"{key}_exact")
    return Fraction(exact) if exact is not None else Fraction(str(domain[key]))


def admits(domain, value):
    if domain is None:
        return False
    lo, hi = boundary(domain, "lower"), boundary(domain, "upper")
    return (value > lo or (domain["include_lower"] and value == lo)) and (
        value < hi or (domain["include_upper"] and value == hi)
    )


@pytest.mark.parametrize(
    "crossing",
    [Fraction(1, 3), Fraction(1, 10**400), Fraction(10**18 - 1, 10**18), Fraction(1, 5)],
)
def test_rounded_open_bounds_preserve_exact_membership(crossing):
    upper_domain = strict_negative_domain(-crossing, Fraction(1))
    lower_domain = strict_negative_domain(crossing, Fraction(-1))
    assert boundary(upper_domain, "upper") == crossing
    assert boundary(lower_domain, "lower") == crossing
    for u in (Fraction(0), crossing / 2, crossing, (crossing + 1) / 2, Fraction(1)):
        assert admits(upper_domain, u) == (0 < u < crossing)
        assert admits(lower_domain, u) == (crossing < u <= 1)
    if crossing == Fraction(1, 5):
        assert "upper_exact" not in upper_domain
        assert "lower_exact" not in lower_domain


def test_report_near_full_load_discloses_nonempty_optical_domain():
    config = json.loads(
        (
            Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
        ).read_text()
    )
    config.update(distance_m=[0.15], utilization=[0.9999999999999999, 1])
    for medium, idle, increment in (
        ("copper", 1.0999999999999999, 0.29999999999999993),
        ("optical", 1.2999999999999998, 0.10000000000000002),
    ):
        config[medium].update(idle_w=[idle, idle], incremental_full_load_w=[increment, increment])
    report = run(config)
    expected_crossing = Fraction(19999999999999990, 19999999999999991)
    for row, winner in zip(report["cases"], ("copper", "optical"), strict=True):
        assert row["comparison"] == f"{winner}_lower_throughout_bounds"
        domains = row["strict_advantage_utilization_domains"]
        assert domains["optical_lower"]["lower"] == 1.0
        assert domains["copper_lower"]["upper"] == 1.0
        assert boundary(domains["optical_lower"], "lower") == expected_crossing
        assert boundary(domains["copper_lower"], "upper") == expected_crossing
        utilization = Fraction(str(row["utilization_per_direction"]))
        assert admits(domains[f"{winner}_lower"], utilization)
        assert not admits(
            domains["copper_lower" if winner == "optical" else "optical_lower"], utilization
        )
        assert not admits(domains["optical_lower"], expected_crossing)
        assert not admits(domains["copper_lower"], expected_crossing)
