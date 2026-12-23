"""Invented aliases for the two-switch power boundary."""

from dataclasses import replace

import pytest

from oma.pilot_ac_roster import ACRoster, Witness, check_ac_roster
from oma.pilot_path import Slot

SLOT = Slot("capture", "copper", 100, 200, "epoch")
FROZEN = ACRoster("meter", "sum", "two-switch-ac", ("a-ac", "b-ac"))


def test_order_of_inputs_does_not_change_combined_scope() -> None:
    got = replace(FROZEN, inputs=("b-ac", "a-ac"))
    assert check_ac_roster(SLOT, FROZEN, (Witness(SLOT, got),)).state == "compatible"


@pytest.mark.parametrize(
    "roster,expected",
    [
        (replace(FROZEN, inputs=("a-ac", "b-ac", "host-ac")), "unexpected_metered_input"),
        (replace(FROZEN, inputs=("a-ac",)), "switch_input_outside_meter"),
        (replace(FROZEN, channel="branch-a"), "meter_channel_or_boundary_changed"),
    ],
)
def test_partial_contradiction_cannot_be_hidden_by_full_matching_record(
    roster: ACRoster, expected: str
) -> None:
    actual = Witness(replace(SLOT, start_us=130, end_us=140), roster)
    result = check_ac_roster(SLOT, FROZEN, (Witness(SLOT, FROZEN), actual))
    assert result.state == "mismatch"
    assert result.reasons == (expected,)


def test_unknown_or_incomplete_roster_coverage_not_compatibility() -> None:
    partial = Witness(replace(SLOT, start_us=101), FROZEN)
    assert check_ac_roster(SLOT, FROZEN, ()).state == "unresolved"
    assert check_ac_roster(SLOT, FROZEN, (partial,)).state == "unresolved"


def test_stale_or_other_clock_evidence_is_rejected() -> None:
    foreign = Witness(replace(SLOT, epoch="prior-boot"), FROZEN)
    with pytest.raises(ValueError, match="does not belong"):
        check_ac_roster(SLOT, FROZEN, (foreign,))


def test_reused_input_alias_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        replace(FROZEN, inputs=("a-ac", "a-ac"))
