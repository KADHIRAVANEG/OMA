"""Offline qualification of two-ended linked idle, not wire silence or EEE telemetry."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds


@dataclass(frozen=True)
class IdleWindow:
    """The accepted half-open power window, with a declared path and time basis."""

    capture: str
    epoch: str
    profile: str
    endpoints: tuple[str, str]
    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        if len(self.endpoints) != 2 or len(set(self.endpoints)) != 2:
            raise ValueError("expected two distinct path endpoint IDs")
        if any(not s.strip() for s in (self.capture, self.epoch, self.profile, *self.endpoints)):
            raise ValueError("missing path identity")
        if (
            type(self.start_us) is not int
            or type(self.end_us) is not int
            or not 0 <= self.start_us < self.end_us
        ):
            raise ValueError("accepted idle window must be positive and half-open")


@dataclass(frozen=True)
class LinkRecord:
    """A continuous state assertion with bounded edges, never a poll extrapolation."""

    witness: str
    capture: str
    endpoint: str
    epoch: str
    profile: str
    state: Literal["linked", "no_link"]
    start_us: Bounds
    end_us: Bounds

    def __post_init__(self) -> None:
        if any(
            not s.strip()
            for s in (self.witness, self.capture, self.endpoint, self.epoch, self.profile)
        ):
            raise ValueError("all link evidence identities are required")
        if self.state not in ("linked", "no_link"):
            raise ValueError("only witnessed physical states can be asserted")
        if self.start_us.lower < 0 or self.start_us.upper > self.end_us.lower:
            raise ValueError("link evidence edges must be ordered")
        if self.start_us.lower == self.end_us.upper:
            raise ValueError("zero-support polls are not interval witnesses")

    @property
    def inner(self) -> tuple[int, int]:
        return self.start_us.upper, self.end_us.lower

    @property
    def outer(self) -> tuple[int, int]:
        return self.start_us.lower, self.end_us.upper


def covered_us(spans: tuple[tuple[int, int], ...], start: int, end: int) -> int:
    """Length of the clipped union, never counting overlapping rows twice."""
    cursor = start
    total = 0
    for a, b in sorted(spans):
        lo, hi = max(a, start, cursor), min(b, end)
        if lo < hi:
            total += hi - lo
            cursor = hi
    return total


def _overlaps(a: tuple[int, int], b: tuple[int, int], window: IdleWindow) -> bool:
    return max(a[0], b[0], window.start_us) < min(a[1], b[1], window.end_us)


@dataclass(frozen=True)
class PortStatus:
    endpoint: str
    state: Literal["linked", "no_link", "unknown", "contradiction"]
    linked_us: int
    no_link_us: int
    possibly_no_link_us: int


def assess_links(window: IdleWindow, records: tuple[LinkRecord, ...]) -> tuple[PortStatus, ...]:
    """Require positive coverage at each endpoint; silence in a log is not link-up."""
    if len({r.witness for r in records}) != len(records):
        raise ValueError("link witness identity must not be reused")
    if any(
        (r.capture, r.epoch, r.profile) != (window.capture, window.epoch, window.profile)
        or r.endpoint not in window.endpoints
        for r in records
    ):
        raise ValueError("link evidence does not match the accepted capture")
    span = window.start_us, window.end_us
    out = []
    for endpoint in window.endpoints:
        linked = tuple(r.inner for r in records if r.endpoint == endpoint and r.state == "linked")
        down = tuple(r.inner for r in records if r.endpoint == endpoint and r.state == "no_link")
        maybe = tuple(r.outer for r in records if r.endpoint == endpoint and r.state == "no_link")
        t_up, t_down, t_maybe = (covered_us(group, *span) for group in (linked, down, maybe))
        state: Literal["linked", "no_link", "unknown", "contradiction"] = "unknown"
        if any(_overlaps(a, b, window) for a in linked for b in down):
            state = "contradiction"
        elif t_down:
            state = "no_link"
        elif t_up == span[1] - span[0] and not t_maybe:
            state = "linked"
        out.append(PortStatus(endpoint, state, t_up, t_down, t_maybe))
    return tuple(out)


@dataclass(frozen=True)
class Workload:
    """Caller-qualified workload accounting for the same accepted power window."""

    evidence: str
    capture: str
    epoch: str
    start_us: int
    end_us: int
    offered_ab_b: int | None
    offered_ba_b: int | None
    delivered_ab_b: int | None
    delivered_ba_b: int | None

    def __post_init__(self) -> None:
        if any(not s.strip() for s in (self.evidence, self.capture, self.epoch)):
            raise ValueError("workload identity is required")
        if (
            type(self.start_us) is not int
            or type(self.end_us) is not int
            or not 0 <= self.start_us < self.end_us
        ):
            raise ValueError("invalid workload support")
        if any(x is not None and (type(x) is not int or x < 0) for x in self.counts):
            raise ValueError("workload byte counts must be nonnegative or missing")

    @property
    def counts(self) -> tuple[int | None, ...]:
        return self.offered_ab_b, self.offered_ba_b, self.delivered_ab_b, self.delivered_ba_b

    def classify(self, window: IdleWindow) -> Literal["idle", "active", "unknown"]:
        if (self.capture, self.epoch, self.start_us, self.end_us) != (
            window.capture,
            window.epoch,
            window.start_us,
            window.end_us,
        ):
            return "unknown"
        if any(x is not None and x > 0 for x in self.counts):
            return "active"
        return "idle" if all(x == 0 for x in self.counts) else "unknown"


@dataclass(frozen=True)
class IdleResult:
    state: Literal["qualified_linked_idle", "not_linked_idle", "unresolved", "contradiction"]
    ports: tuple[PortStatus, ...]
    workload: Literal["idle", "active", "unknown"]


def qualify(
    window: IdleWindow, records: tuple[LinkRecord, ...], workload: Workload | None
) -> IdleResult:
    if workload is not None and workload.evidence in {r.witness for r in records}:
        raise ValueError("workload record ID collides with a link record")
    ports = assess_links(window, records)
    traffic = "unknown" if workload is None else workload.classify(window)
    if any(p.state == "contradiction" for p in ports):
        return IdleResult("contradiction", ports, traffic)
    if any(p.state == "no_link" for p in ports) or traffic == "active":
        return IdleResult("not_linked_idle", ports, traffic)
    if traffic == "idle" and all(p.state == "linked" for p in ports):
        return IdleResult("qualified_linked_idle", ports, traffic)
    return IdleResult("unresolved", ports, traffic)
