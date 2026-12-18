"""Separate path for a verified internally integrated meter counter."""

from dataclasses import dataclass

from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds


@dataclass(frozen=True)
class CounterReading:
    timestamp_us: int
    channel: str
    epoch: str
    total_uj: IntegerBounds

    def __post_init__(self) -> None:
        if type(self.timestamp_us) is not int:
            raise ValueError("timestamp must be integer microseconds")
        if not isinstance(self.channel, str) or not self.channel.strip():
            raise ValueError("channel must be identified")
        if not isinstance(self.epoch, str) or not self.epoch.strip():
            raise ValueError("integration epoch must be identified")


def counter_energy(
    window: MeterInterval, before: CounterReading, after: CounterReading, *, continuous: bool
) -> IntegerBounds:
    """Subtract credible same-channel endpoints; host poll gaps need not imply meter gaps."""
    if continuous is not True:
        raise ValueError("meter-owned continuity must be independently established")
    if (before.timestamp_us, after.timestamp_us) != (window.start_us, window.end_us):
        raise ValueError("counter readings must match the accepted window boundaries")
    if (before.channel, before.epoch) != (after.channel, after.epoch):
        raise ValueError("counter channel or integration epoch changed")
    if after.total_uj.hi < before.total_uj.lo:
        raise ValueError("cumulative counter decreased outside its bounds")
    return IntegerBounds(
        max(0, after.total_uj.lo - before.total_uj.hi), after.total_uj.hi - before.total_uj.lo
    )
