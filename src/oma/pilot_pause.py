"""Read-only evidence about hop-local Ethernet PAUSE counts, not timer occupancy."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval

Direction = Literal["tx", "rx"]


@dataclass(frozen=True)
class Stream:
    trial: str
    port: str
    peer: str
    direction: Direction
    epoch: str

    def __post_init__(self) -> None:
        if not all(x.strip() for x in (self.trial, self.port, self.peer, self.epoch)):
            raise ValueError("trial, port, peer and epoch are required")
        if self.port == self.peer or self.direction not in ("tx", "rx"):
            raise ValueError("diagnostic needs a directed counter on a physical hop")


@dataclass(frozen=True)
class Snapshot:
    """Timestamp bounds for a fresh prefix counter; None means no recognized value."""

    stream: Stream
    time_us: Bounds
    count: int | None

    def __post_init__(self) -> None:
        if self.count is not None and (type(self.count) is not int or self.count < 0):
            raise ValueError("counter must be a nonnegative integer or unavailable")


@dataclass(frozen=True)
class Witness:
    """Explicit interval-wide condition for using a counter as a monotone prefix."""

    stream: Stream
    continuous: bool
    evidence: str

    def __post_init__(self) -> None:
        if type(self.continuous) is not bool or (self.continuous and not self.evidence.strip()):
            raise ValueError("continuity requires an identified witness")


def validate(source: Stream, snapshots: tuple[Snapshot, ...]) -> None:
    """Require one stream and prospectively ordered non-overlapping read bounds."""
    prev: Snapshot | None = None
    for item in snapshots:
        if item.stream != source:
            raise ValueError("counter does not belong to this trial, port, direction and epoch")
        if prev is not None and prev.time_us.upper >= item.time_us.lower:
            raise ValueError("snapshot order must be strictly witnessed")
        prev = item


def monotone_prefixes(snapshots: tuple[Snapshot, ...]) -> tuple[tuple[Bounds, int], ...]:
    """Reject an observed rollback rather than guessing a wrap or treating it as zero."""
    known: list[tuple[Bounds, int]] = []
    for row in snapshots:
        if row.count is None:
            continue
        if known and known[-1][1] > row.count:
            raise ValueError("counter decreased; continuity is not established")
        known.append((row.time_us, row.count))
    return tuple(known)


@dataclass(frozen=True)
class CountEvidence:
    lower: int | None
    upper: int | None


def count_window(
    accepted: MeterInterval, witness: Witness, snapshots: tuple[Snapshot, ...]
) -> CountEvidence:
    """Use internal brackets for the lower bound and enclosing brackets for the upper."""
    validate(witness.stream, snapshots)
    if not witness.continuous:
        return CountEvidence(None, None)
    known = monotone_prefixes(snapshots)
    before = [n for t, n in known if t.upper <= accepted.start_us]
    after = [n for t, n in known if t.lower >= accepted.end_us]
    inside = [n for t, n in known if accepted.start_us <= t.lower and t.upper <= accepted.end_us]
    lower = inside[-1] - inside[0] if len(inside) >= 2 else 0
    upper = after[0] - before[-1] if before and after else None
    return CountEvidence(lower, upper)


Observation = Literal["observed_in_window", "zero_increments", "unresolved"]


def observation(evidence: CountEvidence) -> Observation:
    """Only positive inner evidence locates an increment inside the accepted window."""
    if evidence.lower is not None and evidence.lower > 0:
        return "observed_in_window"
    if evidence.upper == 0:
        return "zero_increments"
    return "unresolved"


@dataclass(frozen=True)
class PeerReports:
    """Two vantage points on one direction; intentionally no summed event count."""

    transmit: CountEvidence
    receive: CountEvidence


def peer_reports(
    tx: Stream, tx_count: CountEvidence, rx: Stream, rx_count: CountEvidence
) -> PeerReports:
    if (
        tx.direction != "tx"
        or rx.direction != "rx"
        or tx.trial != rx.trial
        or (tx.port, tx.peer) != (rx.peer, rx.port)
    ):
        raise ValueError("reports are not opposite views of one directed hop")
    return PeerReports(tx_count, rx_count)


def nominal_timer_s(quanta: int, line_bps: int) -> Fraction:
    """Illustrative decoded PAUSE operand, never derived from a counter delta."""
    if type(quanta) is not int or not 0 <= quanta <= 65535:
        raise ValueError("expected an unsigned 16-bit PAUSE operand")
    if type(line_bps) is not int or line_bps <= 0:
        raise ValueError("line rate must be positive")
    return Fraction(512 * quanta, line_bps)
