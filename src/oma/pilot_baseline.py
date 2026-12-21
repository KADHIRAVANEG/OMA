"""Compose physical path, linked-idle and meter evidence for one paired baseline."""

from dataclasses import dataclass

from oma.meter_aperture import Bounds
from oma.pilot_idle import IdleResult, IdleWindow, LinkRecord, Workload, qualify
from oma.pilot_path import Design, End, Outcome, Slot, Witness, audit


def endpoint_id(end: End) -> str:
    """Injective location ID, independent of the removable module."""
    return f"{len(end.switch)}:{end.switch}:{end.port}"


def expected_window(design: Design, slot: Slot) -> IdleWindow:
    """Derive the link window from the frozen physical plan, not the incoming evidence."""
    link = design.copper if slot.medium == "copper" else design.fiber
    return IdleWindow(
        slot.capture,
        slot.epoch,
        link.link,
        (endpoint_id(link.left), endpoint_id(link.right)),
        slot.start_us,
        slot.end_us,
    )


@dataclass(frozen=True)
class IdleInput:
    """Raw evidence that must agree with the same path and accepted power interval."""

    window: IdleWindow
    links: tuple[LinkRecord, ...]
    workload: Workload | None


def examine_idle(
    design: Design, slot: Slot, record: IdleInput | None
) -> tuple[str, IdleResult | None]:
    """Retain details only when the underlying evidence belongs to this exact leg."""
    if record is None:
        return "missing", None
    if record.window != expected_window(design, slot):
        return "capture_join_mismatch", None
    result = qualify(record.window, record.links, record.workload)
    return result.state, result


@dataclass(frozen=True)
class Meter:
    """An externally qualified total-input mean power bound."""

    witness: str
    boundary: str
    slot: Slot
    mean_uw: Bounds

    def __post_init__(self) -> None:
        if not self.witness.strip() or not self.boundary.strip() or self.mean_uw.lower < 0:
            raise ValueError("meter evidence requires identity, boundary and nonnegative power")


def meter_state(design: Design, slot: Slot, meter: Meter | None) -> str:
    if meter is None:
        return "missing"
    if meter.boundary != design.fixed.meter or meter.slot != slot:
        return "capture_join_mismatch"
    return "bound"


@dataclass(frozen=True)
class Leg:
    capture: str
    path_state: str
    path_issues: tuple[str, ...]
    idle_state: str
    meter_state: str
    admitted_power_uw: Bounds | None


def evaluate(
    design: Design, slot: Slot, path: Outcome, idle: IdleInput | None, meter: Meter | None
) -> Leg:
    if path.capture != slot.capture:
        raise ValueError("physical outcome does not belong to the capture")
    idle_status, _ = examine_idle(design, slot, idle)
    measurement = meter_state(design, slot, meter)
    admitted = (
        meter.mean_uw
        if meter is not None
        and path.state == "compatible"
        and idle_status == "qualified_linked_idle"
        and measurement == "bound"
        else None
    )
    return Leg(slot.capture, path.state, path.issues, idle_status, measurement, admitted)


@dataclass(frozen=True)
class Report:
    pairing: str
    legs: tuple[Leg, ...]
    fiber_minus_copper_uw: Bounds | None


def pair_baselines(
    design: Design,
    slots: tuple[Slot, Slot],
    paths: tuple[Witness, ...],
    idle_inputs: tuple[IdleInput, ...],
    meters: tuple[Meter, ...],
) -> Report:
    if len(slots) != 2 or {s.medium for s in slots} != {"copper", "fiber"}:
        raise ValueError("expected exactly one capture per medium")
    outcomes = audit(design, slots, paths)
    accepted = {s.capture for s in slots}
    ii = {x.window.capture: x for x in idle_inputs}
    mi = {x.slot.capture: x for x in meters}
    if (
        len(ii) != len(idle_inputs)
        or len(mi) != len(meters)
        or not ii.keys() <= accepted
        or not mi.keys() <= accepted
    ):
        raise ValueError("idle and meter records must match the unique frozen capture roster")
    witnesses = (
        [x.witness for x in paths]
        + [x.witness for x in meters]
        + [row.witness for x in idle_inputs for row in x.links]
        + [x.workload.evidence for x in idle_inputs if x.workload is not None]
    )
    if len(set(witnesses)) != len(witnesses):
        raise ValueError("evidence witness IDs may not be reused across capture legs or roles")
    legs = tuple(
        evaluate(design, s, o, ii.get(s.capture), mi.get(s.capture))
        for s, o in zip(slots, outcomes, strict=True)
    )
    by_medium = {s.medium: out.admitted_power_uw for s, out in zip(slots, legs, strict=True)}
    c, f = by_medium["copper"], by_medium["fiber"]
    contrast = None if c is None or f is None else Bounds(f.lower - c.upper, f.upper - c.lower)
    return Report(design.pairing, legs, contrast)
