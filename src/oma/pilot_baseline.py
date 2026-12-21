"""Compose physical path, linked-idle and meter evidence for one paired baseline."""

from dataclasses import dataclass

from oma.pilot_idle import IdleResult, IdleWindow, LinkRecord, Workload, qualify
from oma.pilot_path import Design, End, Slot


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
