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


@dataclass(frozen=True)
class ServiceWindow:
    """Witnessed service endpoints in the named local MONOTONIC session."""

    session: ClockSession
    start_ns: int
    stop_ns: int

    def __post_init__(self) -> None:
        if (
            type(self.start_ns) is not int
            or type(self.stop_ns) is not int
            or not 0 <= self.start_ns < self.stop_ns
        ):
            raise ValueError("service endpoints must be increasing nonnegative integer ns")


@dataclass(frozen=True)
class ReadPair:
    start: ClockRead
    stop: ClockRead


def scoped_growth(window: ServiceWindow, pair: ReadPair, *, outer: bool) -> tuple[int, int]:
    """Reject ties: MONOTONIC may be unchanged across a suspend."""
    a, b = pair.start, pair.stop
    if a.session != window.session or b.session != window.session:
        raise ValueError("clock pair is not bound to the service capture")
    if outer:
        scoped = a.bracket.after_ns < window.start_ns < window.stop_ns < b.bracket.before_ns
    else:
        scoped = window.start_ns < a.bracket.before_ns <= b.bracket.after_ns < window.stop_ns
    if not scoped:
        raise ValueError("clock pair does not strictly bracket the requested scope")
    return nonnegative_growth(a, b)


@dataclass(frozen=True)
class SuspendBounds:
    """In-service interval; no outer evidence means no finite upper bound."""

    lower_ns: int
    upper_ns: int | None

    def qualify(self, allowed_ns: int) -> str:
        if type(allowed_ns) is not int or allowed_ns < 0:
            raise ValueError("allowed suspend must be nonnegative integer ns")
        if self.lower_ns > allowed_ns:
            return "exceeds_allowance"
        if self.upper_ns is not None and self.upper_ns <= allowed_ns:
            return "within_allowance"
        return "unknown"


def service_bounds(
    window: ServiceWindow, *, outer: ReadPair | None, inner: ReadPair | None
) -> SuspendBounds:
    """Covering reads bound from above; contained reads bound from below."""
    upper = scoped_growth(window, outer, outer=True)[1] if outer is not None else None
    lower = scoped_growth(window, inner, outer=False)[0] if inner is not None else 0
    if outer is not None and inner is not None:
        nonnegative_growth(outer.start, inner.start)
        nonnegative_growth(inner.stop, outer.stop)
        if (
            local_growth(inner.start, outer.stop)[1] < 0
            or local_growth(outer.start, inner.stop)[1] < 0
        ):
            raise ValueError("joined witnesses imply backwards offset")
        if upper is not None and lower > upper:
            raise ValueError("inner suspend lower bound exceeds outer upper bound")
    return SuspendBounds(lower, upper)


def combine_hosts(
    expected: tuple[ClockSession, ...],
    evidence: dict[ClockSession, SuspendBounds],
    allowed_ns: int,
) -> tuple[str, dict[str, str]]:
    """Require every predeclared traffic host for a positive diagnostic."""
    if not expected or len({session.host for session in expected}) != len(expected):
        raise ValueError("expected distinct traffic hosts in a nonempty roster")
    if not evidence.keys() <= set(expected):
        raise ValueError("clock evidence is outside the declared roster")
    by_host = {
        session.host: evidence.get(session, SuspendBounds(0, None)).qualify(allowed_ns)
        for session in expected
    }
    statuses = set(by_host.values())
    if "exceeds_allowance" in statuses:
        overall = "exceeds_allowance"
    elif statuses == {"within_allowance"}:
        overall = "within_allowance"
    else:
        overall = "unknown"
    return overall, by_host
