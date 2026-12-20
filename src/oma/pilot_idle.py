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
