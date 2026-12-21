"""Compose physical path, linked-idle and meter evidence for one paired baseline."""


from oma.pilot_idle import IdleWindow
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
