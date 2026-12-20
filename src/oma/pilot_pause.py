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
