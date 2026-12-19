from fractions import Fraction as F

from oma.meter_coverage import MeterInterval
from oma.meter_integration import Substitution


def test_substitution_replaces_and_does_not_double_count_inserted_energy():
    e = Substitution("event", MeterInterval(0, 600_000), (F(4), F(12)), (F(8), F(8)), "fixture")
    assert e.correction_uj == (F(-2_400_000), F(2_400_000))
    small = Substitution("small", MeterInterval(0, 1), (F(1), F(2)), (F(3), F(4)), "fixture")
    assert small.correction_uj == (F(-3), F(-1))
