"""Check the dependence of relative savings on a common power boundary."""

import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import pytest

from oma.matched_link import run

CONFIG = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"


@pytest.mark.parametrize(
    "extra, threshold, worst_full",
    [
        ("0", "0.7375", "0.1875"),
        ("0.40", "0.8625", "9/68"),
        ("0.84", "1", "0.1"),
        ("0.85", "1.003125", "18/181"),
    ],
)
def test_common_load_dilutes_relative_saving_without_changing_strict_sign(
    extra, threshold, worst_full
):
    base = json.loads(CONFIG.read_text())
    overhead = F(extra)
    min_u = F(threshold)

    # Enumerate every allowed combination independently (not just the selected worst pair).
    def savings(u):
        powers = {}
        for medium in ("copper", "optical"):
            idle, inc = (
                [F(str(v)) for v in base[medium][key]]
                for key in ("idle_w", "incremental_full_load_w")
            )
            powers[medium] = [i + u * p + overhead for i, p in product(idle, inc)]
        return [1 - op / cu for op, cu in product(powers["optical"], powers["copper"])]

    assert min(savings(F(1))) == F(worst_full)
    # The algebraic threshold may lie outside the valid model domain [0,1].
    assert min(savings(min_u)) == F("0.1")
    assert min(savings(min_u - F("0.000001"))) < F("0.1")
    assert (min(savings(F(1))) >= F("0.1")) == (min_u <= 1)

    shifted = json.loads(CONFIG.read_text())
    for medium in ("copper", "optical"):
        shifted[medium]["idle_w"] = [
            float(F(str(value)) + overhead) for value in shifted[medium]["idle_w"]
        ]
    original = run(base)
    extended = run(shifted)
    assert len(original["cases"]) == len(extended["cases"]) == 20
    for before, after in zip(original["cases"], extended["cases"], strict=True):
        for key in (
            "comparison",
            "optical_minus_copper_power_w",
            "strict_advantage_utilization_domains",
        ):
            assert before[key] == after[key]
        for medium in ("copper", "optical"):
            assert before[medium]["budget_status"] == after[medium]["budget_status"]
            assert (
                before[medium]["useful_ceiling_aggregate_bps"]
                == after[medium]["useful_ceiling_aggregate_bps"]
            )
            for endpoint in ("lo", "hi"):
                assert after[medium]["provisioned_power_w"][endpoint] == pytest.approx(
                    before[medium]["provisioned_power_w"][endpoint] + float(overhead)
                )
