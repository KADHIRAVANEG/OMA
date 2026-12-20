"""Offline Linux suspend evidence for a single host's traffic clock."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ClockBracket:
    """One BOOTTIME read bracketed by two MONOTONIC reads, in integer ns."""

    before_ns: int
    boot_ns: int
    after_ns: int

    def __post_init__(self) -> None:
        values = (self.before_ns, self.boot_ns, self.after_ns)
        if any(type(value) is not int or value < 0 for value in values):
            raise ValueError("clock timestamps must be nonnegative integer nanoseconds")
        if self.after_ns < self.before_ns:
            raise ValueError("MONOTONIC bracket runs backwards")

    @property
    def offset(self) -> tuple[int, int]:
        return self.boot_ns - self.after_ns, self.boot_ns - self.before_ns


@dataclass(frozen=True)
class ClockSession:
    """Collector-provided provenance; sameness is required but not authenticated."""

    host: str
    boot: str
    namespace: str
    capture: str

    def __post_init__(self) -> None:
        if any(
            type(value) is not str or not value.strip() or value.strip() != value
            for value in (self.host, self.boot, self.namespace, self.capture)
        ):
            raise ValueError("clock session identifiers must be nonempty exact strings")


@dataclass(frozen=True)
class ClockRead:
    session: ClockSession
    bracket: ClockBracket


def local_growth(start: ClockRead, stop: ClockRead) -> tuple[int, int]:
    """Raw growth bounds; negative growth is not yet interpreted."""
    if start.session != stop.session:
        raise ValueError("clock reads do not share a host, boot, namespace and capture")
    a, b = start.bracket, stop.bracket
    if a.after_ns > b.before_ns or a.boot_ns > b.boot_ns:
        raise ValueError("clock reads overlap or are out of order")
    a_lo, a_hi = a.offset
    b_lo, b_hi = b.offset
    return b_lo - a_hi, b_hi - a_lo


def nonnegative_growth(start: ClockRead, stop: ClockRead) -> tuple[int, int]:
    """Intersect raw bounds with nondecreasing suspend accumulation."""
    lower, upper = local_growth(start, stop)
    if upper < 0:
        raise ValueError("offset shrank beyond reading uncertainty")
    return max(0, lower), upper
