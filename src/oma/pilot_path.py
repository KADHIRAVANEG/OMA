"""Offline identity checks for a planned two-switch Gigabit comparison."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class End:
    """Physical terminating switch, port, insertion type and explicit module token."""

    switch: str
    port: str
    kind: Literal["cage", "native"]
    module: str | None

    def __post_init__(self) -> None:
        if not self.switch.strip() or not self.port.strip():
            raise ValueError("physical switch and port IDs are required")
        if self.kind not in ("cage", "native"):
            raise ValueError("unknown interface kind")
        if self.kind == "cage" and (self.module is None or not self.module.strip()):
            raise ValueError("plug-in interface requires an identified module")
        if self.kind == "native" and self.module is not None:
            raise ValueError("native interface cannot claim a plug-in module")

    @property
    def location(self) -> tuple[str, str]:
        return self.switch, self.port


@dataclass(frozen=True)
class Link:
    """Ordered A and B switch sides, one installed path token and medium."""

    medium: Literal["copper", "fiber"]
    left: End
    right: End
    link: str

    def __post_init__(self) -> None:
        if not self.link.strip() or self.medium not in ("copper", "fiber"):
            raise ValueError("media kind and path identity are required")
        if self.left.switch == self.right.switch:
            raise ValueError("comparison requires two distinct switches")
        if self.left.module is not None and self.left.module == self.right.module:
            raise ValueError("the two active modules cannot share one identity")


@dataclass(frozen=True)
class Fixed:
    """Referenced non-uplink topology and metered boundary kept the same in both runs."""

    meter: str
    access_a: str
    access_b: str
    traffic_profile: str

    def __post_init__(self) -> None:
        if any(
            not x.strip() for x in (self.meter, self.access_a, self.access_b, self.traffic_profile)
        ):
            raise ValueError("the meter boundary and unchanged access path IDs are required")


@dataclass(frozen=True)
class Design:
    copper: Link
    fiber: Link
    fixed: Fixed
    pairing: Literal["same_cages", "configured_systems"]

    def __post_init__(self) -> None:
        if self.copper.medium != "copper" or self.fiber.medium != "fiber":
            raise ValueError("expected ordered copper then fiber")
        if self.copper.link == self.fiber.link:
            raise ValueError("the two media builds require distinct path IDs")
        if (
            self.copper.left.switch != self.fiber.left.switch
            or self.copper.right.switch != self.fiber.right.switch
        ):
            raise ValueError("ordered switch identities must not change")
        if self.pairing not in ("same_cages", "configured_systems"):
            raise ValueError("comparison basis must be explicit")
        if self.pairing == "same_cages" and any(
            a.kind != "cage" or b.kind != "cage" or a.location != b.location
            for a, b in ((self.copper.left, self.fiber.left), (self.copper.right, self.fiber.right))
        ):
            raise ValueError("same-cage mode requires the same two plug-in locations")


@dataclass(frozen=True)
class Slot:
    """Accepted half-open window for one frozen physical configuration."""

    capture: str
    medium: Literal["copper", "fiber"]
    start_us: int
    end_us: int
    epoch: str

    def __post_init__(self) -> None:
        if not self.capture.strip() or not self.epoch.strip():
            raise ValueError("capture and epoch IDs are required")
        if self.medium not in ("copper", "fiber"):
            raise ValueError("unknown medium")
        if (
            type(self.start_us) is not int
            or type(self.end_us) is not int
            or not 0 <= self.start_us < self.end_us
        ):
            raise ValueError("invalid interval")


@dataclass(frozen=True)
class Witness:
    """An externally supported state interval, not merely two matching polls."""

    witness: str
    slot: Slot
    link: Link
    fixed: Fixed

    def __post_init__(self) -> None:
        if not self.witness.strip():
            raise ValueError("witness identity is required")


def differences(planned: Link, fixed: Fixed, witness: Witness) -> tuple[str, ...]:
    """Keep the exact changed identity visible instead of calling it all media."""
    got = witness.link
    out = []
    if got.medium != planned.medium:
        out.append("media_kind_changed")
    if got.link != planned.link:
        out.append("path_id_changed")
    for side, actual, expected in (("a", got.left, planned.left), ("b", got.right, planned.right)):
        if actual.location != expected.location:
            out.append(side + "_physical_port_changed")
        if actual.kind != expected.kind:
            out.append(side + "_interface_kind_changed")
        if actual.module != expected.module:
            out.append(side + "_module_changed")
    for name in ("meter", "access_a", "access_b", "traffic_profile"):
        if getattr(witness.fixed, name) != getattr(fixed, name):
            out.append(name + "_changed")
    return tuple(out)


def span_state(slot: Slot, observed: Slot) -> Literal["covers", "partial", "foreign"]:
    """Only an identity-bound interval containing the accepted window may qualify."""
    if (slot.capture, slot.medium, slot.epoch) != (
        observed.capture,
        observed.medium,
        observed.epoch,
    ):
        return "foreign"
    if observed.start_us <= slot.start_us and observed.end_us >= slot.end_us:
        return "covers"
    if max(slot.start_us, observed.start_us) < min(slot.end_us, observed.end_us):
        return "partial"
    return "foreign"


@dataclass(frozen=True)
class Outcome:
    capture: str
    state: Literal["compatible", "mismatch", "unresolved"]
    issues: tuple[str, ...]


def audit(
    design: Design, slots: tuple[Slot, ...], witnesses: tuple[Witness, ...]
) -> tuple[Outcome, ...]:
    """Evaluate frozen capture roster; no compatible verdict without coverage."""
    roster = {s.capture: s for s in slots}
    ids = {w.witness for w in witnesses}
    if len(roster) != len(slots) or len(ids) != len(witnesses):
        raise ValueError("capture and witness IDs must be unique")
    if {s.medium for s in slots} != {"copper", "fiber"} or len({s.epoch for s in slots}) != 1:
        raise ValueError("require both media and one clock epoch")
    if any(a.end_us > b.start_us for a, b in zip(slots, slots[1:], strict=False)):
        raise ValueError("power windows must be chronological and disjoint")
    grouped: dict[str, list[Witness]] = {}
    for w in witnesses:
        s = roster.get(w.slot.capture)
        if s is None or span_state(s, w.slot) == "foreign":
            raise ValueError("foreign witness cannot be assigned to this roster")
        grouped.setdefault(s.capture, []).append(w)
    out = []
    for s in slots:
        expected = design.copper if s.medium == "copper" else design.fiber
        rows = grouped.get(s.capture, [])
        deviations = {m for w in rows for m in differences(expected, design.fixed, w)}
        if deviations:
            out.append(Outcome(s.capture, "mismatch", tuple(sorted(deviations))))
        elif any(span_state(s, w.slot) == "covers" for w in rows):
            out.append(Outcome(s.capture, "compatible", ()))
        else:
            out.append(Outcome(s.capture, "unresolved", ("missing_continuous_identity",)))
    return tuple(out)
