from itertools import product

import pytest

import oma.pilot_meter_leg as mod
from oma.meter_aperture import Bounds


def test_exact_extrema_from_both_arm_intervals():
    r, c = Bounds(7, 10), Bounds(8, 12)
    possible = [y - x for x, y in product(range(7, 11), range(8, 13))]
    assert mod.candidate_minus_reference(r, c) == Bounds(min(possible), max(possible))
    with pytest.raises(ValueError, match="negative"):
        mod.candidate_minus_reference(Bounds(-1, 0), c)


def test_empty_leg_identity_is_not_traceable():
    with pytest.raises(ValueError, match="requires"):
        mod.Leg("one", "lab", "candidate", " ")


def test_surviving_observation_needs_a_defined_boundary_and_meter_record():
    leg = mod.Leg("one", "lab", "candidate", "traffic-c")
    with pytest.raises(ValueError, match="duration"):
        mod.Boundary("two-switch AC input", True)
    with pytest.raises(ValueError, match="meter record"):
        mod.SurvivingMeterLeg(leg, mod.Boundary("AC", 10), " ", Bounds(8, 10))
