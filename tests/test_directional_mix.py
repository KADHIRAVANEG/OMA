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
