"""Read-only evidence about hop-local Ethernet PAUSE counts, not timer occupancy."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds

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
