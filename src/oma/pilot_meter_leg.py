"""Derive a conditional missing-meter contrast with both operands traceable."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds
from oma.pilot_block_roster import BlockRecord, MissingMeterEnvelope

Arm = Literal["reference", "candidate"]


@dataclass(frozen=True)
class Leg:
    """Externally bound identity of one service-qualified leg."""

    block: str
    scope: str
    arm: Arm
    service_capture: str

    def __post_init__(self) -> None:
        if not all(x.strip() for x in (self.block, self.scope, self.service_capture)):
            raise ValueError("leg requires block, scope and service capture")
        if self.arm not in ("reference", "candidate"):
            raise ValueError("unknown comparison arm")


def candidate_minus_reference(reference_uw: Bounds, candidate_uw: Bounds) -> Bounds:
    """Interval subtraction without assuming shared calibration cancellation."""
    if min(reference_uw.lower, candidate_uw.lower) < 0:
        raise ValueError("absolute mean input power cannot be negative")
    return Bounds(candidate_uw.lower - reference_uw.upper, candidate_uw.upper - reference_uw.lower)


@dataclass(frozen=True)
class Boundary:
    """Shared electrical plane and service-window duration for both arms."""

    plane: str
    duration_us: int

    def __post_init__(self) -> None:
        if not self.plane.strip() or type(self.duration_us) is not int or self.duration_us <= 0:
            raise ValueError("positive duration and named power boundary required")


@dataclass(frozen=True)
class SurvivingMeterLeg:
    leg: Leg
    boundary: Boundary
    meter_record: str
    power_uw: Bounds

    def __post_init__(self) -> None:
        if not self.meter_record.strip() or self.power_uw.lower < 0:
            raise ValueError("retained meter record and absolute power bounds required")


@dataclass(frozen=True)
class MissingMeterLeg:
    """Prespecified absolute bound for an unobserved meter leg, not a substitute reading."""

    leg: Leg
    boundary: Boundary
    source: str
    rationale: str
    power_uw: Bounds

    def __post_init__(self) -> None:
        if not self.source.strip() or not self.rationale.strip() or self.power_uw.lower < 0:
            raise ValueError("missing leg needs its own bound source and rationale")


@dataclass(frozen=True)
class Lineage:
    surviving: SurvivingMeterLeg
    missing: MissingMeterLeg

    def __post_init__(self) -> None:
        a, b = self.surviving.leg, self.missing.leg
        if (a.block, a.scope) != (b.block, b.scope):
            raise ValueError("legs must belong to one scoped block")
        if a.arm == b.arm or a.service_capture == b.service_capture:
            raise ValueError("legs need distinct arms and captures")
        if self.surviving.boundary != self.missing.boundary:
            raise ValueError("power boundaries or window durations do not match")
        if self.missing.source in {
            self.surviving.meter_record,
            a.service_capture,
            b.service_capture,
        }:
            raise ValueError("fallback source aliases captured evidence")

    def derive(self, outcome: BlockRecord) -> MissingMeterEnvelope:
        """Bind the two arm IDs to the roster's reference/candidate capture order."""
        a, b = self.surviving, self.missing
        reference, candidate = (a, b) if a.leg.arm == "reference" else (b, a)
        if (
            outcome.block_id != a.leg.block
            or outcome.scope != a.leg.scope
            or outcome.service != "met"
            or outcome.delta_uw is not None
            or outcome.capture_ids != (reference.leg.service_capture, candidate.leg.service_capture)
        ):
            raise ValueError("lineage requires the exact matched-service missing contrast")
        return MissingMeterEnvelope(
            outcome.block_id,
            outcome.scope,
            candidate_minus_reference(reference.power_uw, candidate.power_uw),
            b.rationale,
        )

    def provenance(self, outcome: BlockRecord) -> dict[str, object]:
        """Show both original operands, not just the signed fallback interval."""
        envelope = self.derive(outcome)
        a, b = self.surviving, self.missing
        return {
            "id": envelope.block_id,
            "scope": envelope.scope,
            "plane": a.boundary.plane,
            "duration_us": a.boundary.duration_us,
            "retained_meter": {
                "arm": a.leg.arm,
                "service_capture": a.leg.service_capture,
                "record": a.meter_record,
                "power_uw": [a.power_uw.lower, a.power_uw.upper],
            },
            "conditional_bound": {
                "arm": b.leg.arm,
                "service_capture": b.leg.service_capture,
                "source": b.source,
                "rationale": b.rationale,
                "power_uw": [b.power_uw.lower, b.power_uw.upper],
            },
            "conditional_delta_uw": [envelope.delta_uw.lower, envelope.delta_uw.upper],
        }


def bind_lineage(
    outcomes: tuple[BlockRecord, ...], entries: tuple[Lineage, ...]
) -> tuple[tuple[Lineage, BlockRecord], ...]:
    """Prevent duplicate meter evidence and ambiguous per-block derivations."""
    indexed = {r.block_id: r for r in outcomes}
    if len(indexed) != len(outcomes):
        raise ValueError("duplicate outcome")
    service_ids = {k for r in outcomes for k in (r.capture_ids or ())}
    meter_ids: set[str] = set()
    sources = {entry.missing.source for entry in entries}
    if sources.intersection(service_ids):
        raise ValueError("fallback source aliases a service capture")
    blocks: set[str] = set()
    bound = []
    for entry in entries:
        block = entry.surviving.leg.block
        meter_id = entry.surviving.meter_record
        if meter_id in meter_ids or meter_id in sources:
            raise ValueError("retained meter record reused or aliased")
        if block in blocks or block not in indexed:
            raise ValueError("duplicate lineage or block has no outcome")
        outcome = indexed[block]
        entry.derive(outcome)
        blocks.add(block)
        meter_ids.add(meter_id)
        bound.append((entry, outcome))
    return tuple(bound)
