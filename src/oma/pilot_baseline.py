"""Compose physical path, linked-idle and meter evidence for one paired baseline."""

from dataclasses import dataclass

from oma.meter_aperture import Bounds
from oma.pilot_idle import IdleResult, IdleWindow, LinkRecord, Workload, qualify
from oma.pilot_path import Design, End, Outcome, Slot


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
