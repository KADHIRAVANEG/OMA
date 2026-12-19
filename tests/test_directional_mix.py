from fractions import Fraction as F

import pytest

from oma.directional_mix import (
    Medium,
    Qualification,
    Workload,
    compare,
    feasible_ab_share,
    fixed_total_envelope,
)


def band(lo: str, hi: str) -> tuple[F, F]:
    return F(lo), F(hi)


CU = Medium(band(".44", ".46"), band(".11", ".13"), band(".41", ".43"))
OP = Medium(band(".49", ".51"), band(".31", ".33"), band(".11", ".13"))
PASS = Qualification(True, True)
CAP = 28_000_000_000


@pytest.mark.parametrize(
    ("ab", "ba", "low", "high", "ranking"),
    [
        ("3/4", "1/4", ".085", ".165", "copper_lower"),
        ("1/4", "3/4", "-.165", "-.085", "optical_lower"),
        ("1/2", "1/2", "-.04", ".04", "unresolved"),
    ],
)
def test_same_useful_rate_opposite_rankings(ab, ba, low, high, ranking):
    load = Workload(F(ab), F(ba), CAP)
    outcome = compare(load, CU, OP, PASS, PASS)
    assert load.useful_rate_bps == CAP
    assert outcome.delta_w == band(low, high)
    assert outcome.delta_j_per_bit == (F(low) / CAP, F(high) / CAP)
    assert outcome.ranking == ranking


def test_idle_keeps_pair_power_without_defining_energy_per_bit():
    load = Workload(F(0), F(0), CAP)
    assert CU.power(load) == CU.fixed_w
    outcome = compare(load, CU, OP, PASS, PASS)
    assert outcome.delta_j_per_bit is None
    assert outcome.ranking == "idle_no_useful_bits"


@pytest.mark.parametrize("unknown", [Qualification(None, True), Qualification(True, False)])
def test_unqualified_reverse_path_blocks_rank_even_with_zero_reverse_load(unknown):
    outcome = compare(Workload(F(1), F(0), CAP), CU, OP, PASS, unknown)
    assert outcome.delta_j_per_bit is None
    assert outcome.ranking == "unqualified"


def test_doubling_the_ceiling_halves_joules_per_bit_not_watts():
    a = compare(Workload(F(3, 4), F(1, 4), CAP), CU, OP, PASS, PASS)
    b = compare(Workload(F(3, 4), F(1, 4), 2 * CAP), CU, OP, PASS, PASS)
    assert a.delta_w == b.delta_w
    assert a.delta_j_per_bit and b.delta_j_per_bit
    assert tuple(2 * v for v in b.delta_j_per_bit) == a.delta_j_per_bit


def test_split_envelope_matches_explicit_load_and_coefficient_corners():
    from itertools import product

    coefficients = tuple(
        product(
            CU.fixed_w,
            CU.ab_increment_w,
            CU.ba_increment_w,
            OP.fixed_w,
            OP.ab_increment_w,
            OP.ba_increment_w,
        )
    )
    for steps in range(17):
        inputs = [(F(a, 8), F(steps - a, 8)) for a in range(9) if 0 <= steps - a <= 8]
        values = [
            fo + a * ao + b * bo - (fc + a * ac + b * bc)
            for a, b in inputs
            for fc, ac, bc, fo, ao, bo in coefficients
        ]
        assert fixed_total_envelope(F(steps, 8), CU, OP) == (min(values), max(values))
    assert feasible_ab_share(F(3, 2)) == (F(1, 2), F(1))


@pytest.mark.parametrize("bad", [F(-1), F(3)])
def test_total_above_either_physical_aggregate_bound_is_rejected(bad):
    with pytest.raises(ValueError):
        feasible_ab_share(bad)


def test_standalone_fixture_replays_exactly():
    import hashlib
    from pathlib import Path

    from oma.directional_mix import replay

    raw = Path("docs/research/fixtures/directional-mix-hypothetical.json").read_bytes()
    result = replay(raw)
    assert result["evidence"] == "hypothetical"
    assert result["input_sha256"] == hashlib.sha256(raw).hexdigest()
    assert isinstance(result["rows"], list)
    assert [r["ranking"] for r in result["rows"]] == ["copper_lower", "unresolved", "optical_lower"]
    assert {tuple(r["all_splits_delta_w"]) for r in result["rows"]} == {("-29/100", "29/100")}
    with pytest.raises(ValueError, match="hypothetical assumptions"):
        replay(raw.replace(b'"hypothetical"', b'"measured"'))
