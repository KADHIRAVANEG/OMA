"""Join loaded service and energy after each capture is independently qualified."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_coverage import EnergyBin, MeterInterval, assess_coverage, total_energy
from oma.paired_link import Observation, PairedDecision, compare
from oma.pilot_path import Slot
from oma.receiver_evidence import DeliveryEvidence, qualify_delivery

Direction = Literal["forward", "reverse"]


@dataclass(frozen=True)
class Delivered:
    """Direction is assigned by ordered test endpoints, not by file order."""

    slot: Slot
    direction: Direction
    profile: str
    evidence: DeliveryEvidence


@dataclass(frozen=True)
class Integrated:
    """Qualified meter apertures already mapped to the window clock."""

    slot: Slot
    boundary: str
    bins: tuple[EnergyBin, ...]


@dataclass(frozen=True)
class Plan:
    """One predeclared accepted-window pair, not a complete counterbalanced roster."""

    copper: Slot
    fiber: Slot
    profile: str
    boundary: str
    minimum_bps: int
    tolerance_ppm: int
    max_missing: int
    max_missing_run: int

    def __post_init__(self) -> None:
        if self.copper.medium != "copper" or self.fiber.medium != "fiber":
            raise ValueError("expected copper then fiber")
        if self.copper.capture == self.fiber.capture:
            raise ValueError("capture IDs must be distinct")
        if self.copper.epoch != self.fiber.epoch:
            raise ValueError("expected one common clock epoch")
        if max(self.copper.start_us, self.fiber.start_us) < min(
            self.copper.end_us, self.fiber.end_us
        ):
            raise ValueError("pair windows cannot overlap")
        if not self.profile.strip() or not self.boundary.strip():
            raise ValueError("explicit profile and boundary required")
        if type(self.minimum_bps) is not int or self.minimum_bps <= 0:
            raise ValueError("minimum_bps must be positive")
        if type(self.tolerance_ppm) is not int or not 0 <= self.tolerance_ppm < 1_000_000:
            raise ValueError("invalid tolerance_ppm")
        if any(type(x) is not int or x < 0 for x in (self.max_missing, self.max_missing_run)):
            raise ValueError("missing limits must be nonnegative integers")


def evaluate(
    plan: Plan, deliveries: tuple[Delivered, ...], meters: tuple[Integrated, ...]
) -> PairedDecision:
    """Withhold energy if any joined operand fails; never substitute a neighboring leg."""
    slots = {s.capture: s for s in (plan.copper, plan.fiber)}
    service = {(d.slot.capture, d.direction): d for d in deliveries}
    metering = {m.slot.capture: m for m in meters}
    if len(service) != len(deliveries) or len(metering) != len(meters):
        raise ValueError("ambiguous evidence for a capture role")
    if not metering.keys() <= slots.keys() or any(
        cap not in slots or direction not in ("forward", "reverse") for cap, direction in service
    ):
        raise ValueError("evidence outside the frozen roster")
    reasons: list[str] = []
    observations = []
    energies = []
    for slot in (plan.copper, plan.fiber):
        before = len(reasons)
        counts = []
        for direction in ("forward", "reverse"):
            record = service.get((slot.capture, direction))
            label = f"{slot.medium}_{direction}"
            if record is None:
                reasons.append(f"{label}_receiver_missing")
            elif record.slot != slot or record.profile != plan.profile:
                reasons.append(f"{label}_receiver_join_mismatch")
            elif not record.evidence.capture_complete:
                # A first shakedown requires a positively complete export.
                reasons.append(f"{label}_receiver_incomplete")
            else:
                result = qualify_delivery(
                    record.evidence,
                    max_missing=plan.max_missing,
                    max_missing_run=plan.max_missing_run,
                )
                if result.outcome != "pass":
                    reasons.append(f"{label}_receiver_{result.outcome}")
                counts.append(record.evidence.useful_bits)
        meter = metering.get(slot.capture)
        window = MeterInterval(slot.start_us, slot.end_us)
        if meter is None:
            reasons.append(f"{slot.medium}_meter_missing")
        elif meter.slot != slot or meter.boundary != plan.boundary:
            reasons.append(f"{slot.medium}_meter_join_mismatch")
        else:
            coverage = assess_coverage(window, meter.bins)
            energy = total_energy(coverage)
            if energy is None:
                reasons.append(f"{slot.medium}_meter_uncovered")
            else:
                energies.append(energy)
        if before == len(reasons):
            observations.append(Observation(window.duration_us, counts[0], counts[1], True))
    if reasons:
        return PairedDecision("not_comparable", tuple(reasons))
    return compare(
        observations[0],
        observations[1],
        copper_energy_uj=energies[0],
        optical_energy_uj=energies[1],
        minimum_bps=plan.minimum_bps,
        tolerance_ppm=plan.tolerance_ppm,
    )
