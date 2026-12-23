"""Verify the physical load identities covered by the two-switch AC boundary."""

from dataclasses import dataclass
from typing import Literal

from oma.pilot_path import Slot, span_state


@dataclass(frozen=True)
class ACRoster:
    """An identified meter channel, point of measurement, and complete input roster."""

    meter: str
    channel: str
    boundary: str
    inputs: tuple[str, ...]

    def __post_init__(self) -> None:
        if any(
            not item.strip() for item in (self.meter, self.channel, self.boundary, *self.inputs)
        ):
            raise ValueError("meter, channel, boundary and input aliases must be identified")
        if len(set(self.inputs)) != len(self.inputs):
            raise ValueError("duplicate input alias")


@dataclass(frozen=True)
class Witness:
    """Independent positive evidence of the complete roster during a continuous span."""

    slot: Slot
    roster: ACRoster


@dataclass(frozen=True)
class Result:
    state: Literal["compatible", "mismatch", "unresolved"]
    reasons: tuple[str, ...]


def check_ac_roster(slot: Slot, expected: ACRoster, witnesses: tuple[Witness, ...]) -> Result:
    """An unchanged label or a complete export cannot substitute for this scope check."""
    if len(expected.inputs) != 2:
        raise ValueError("the pilot plan must name exactly two switch AC inputs")
    reasons: set[str] = set()
    covered = False
    for row in witnesses:
        span = span_state(slot, row.slot)
        if span == "foreign":
            raise ValueError("AC roster evidence does not belong to this accepted window")
        actual = row.roster
        if (actual.meter, actual.channel, actual.boundary) != (
            expected.meter,
            expected.channel,
            expected.boundary,
        ):
            reasons.add("meter_channel_or_boundary_changed")
        if set(expected.inputs) - set(actual.inputs):
            reasons.add("switch_input_outside_meter")
        if set(actual.inputs) - set(expected.inputs):
            reasons.add("unexpected_metered_input")
        covered |= span == "covers"
    if reasons:
        return Result("mismatch", tuple(sorted(reasons)))
    if not covered:
        return Result("unresolved", ("continuous_ac_scope_unverified",))
    return Result("compatible", ())
