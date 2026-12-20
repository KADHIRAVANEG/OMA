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


def lineage(*, switched=False, source="envelope-1", missing_plane="AC"):
    retained_arm = "candidate" if switched else "reference"
    missing_arm = "reference" if switched else "candidate"
    return mod.Lineage(
        mod.SurvivingMeterLeg(
            mod.Leg("one", "lab", retained_arm, "capture-a"),
            mod.Boundary("AC", 10),
            "meter-a",
            Bounds(8_000_000, 8_020_000),
        ),
        mod.MissingMeterLeg(
            mod.Leg("one", "lab", missing_arm, "capture-b"),
            mod.Boundary(missing_plane, 10),
            source,
            "independent synthetic bounds",
            Bounds(8_150_000, 8_220_000),
        ),
    )


def test_lineage_rejects_aliasing_and_power_boundary_mismatch():
    with pytest.raises(ValueError, match="aliases"):
        lineage(source="meter-a")
    with pytest.raises(ValueError, match="boundaries"):
        lineage(missing_plane="DC")


def test_derivation_is_directional_and_requires_exact_capture_order():
    from oma.pilot_block_roster import BlockRecord

    result = lineage()
    forward = BlockRecord("one", "lab", "met", ("capture-a", "capture-b"), None)
    reverse = BlockRecord("one", "lab", "met", ("capture-b", "capture-a"), None)
    assert result.derive(forward).delta_uw == Bounds(130_000, 220_000)
    assert lineage(switched=True).derive(reverse).delta_uw == Bounds(-220_000, -130_000)
    with pytest.raises(ValueError, match="exact"):
        result.derive(reverse)
    with pytest.raises(ValueError, match="exact"):
        result.derive(BlockRecord("one", "lab", "failed", None, None))


def test_provenance_keeps_observed_and_conditional_operands_distinct():
    from oma.pilot_block_roster import BlockRecord

    r = lineage()
    out = r.provenance(BlockRecord("one", "lab", "met", ("capture-a", "capture-b"), None))
    assert out["retained_meter"] == {
        "arm": "reference",
        "record": "meter-a",
        "service_capture": "capture-a",
        "power_uw": [8_000_000, 8_020_000],
    }
    assert out["conditional_delta_uw"] == [130_000, 220_000]


def test_roster_binding_rejects_duplicate_lineage_and_alias_to_other_capture():
    from oma.pilot_block_roster import BlockRecord

    row = BlockRecord("one", "lab", "met", ("capture-a", "capture-b"), None)
    unrelated = BlockRecord("two", "lab", "met", ("capture-c", "capture-d"), None)
    assert mod.bind_lineage((row,), (lineage(),))[0][1] == row
    with pytest.raises(ValueError, match="reused|duplicate"):
        mod.bind_lineage((row,), (lineage(), lineage()))
    with pytest.raises(ValueError, match="aliases"):
        mod.bind_lineage((row, unrelated), (lineage(source="capture-c"),))
