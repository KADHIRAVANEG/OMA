"""Reconcile a recorder drop counter, not a delivery or coverage verdict."""

from dataclasses import dataclass
from typing import Literal

CounterMode = Literal["read_reset", "cumulative"]


@dataclass(frozen=True)
class Sample:
    """One scoped read of one statistic, or None when it was not supported/read."""

    time_us: int
    scope: str
    mode: CounterMode
    count: int | None

    def __post_init__(self) -> None:
        if type(self.time_us) is not int or not self.scope.strip():
            raise ValueError("sample time and capture scope required")
        if self.mode not in ("read_reset", "cumulative"):
            raise ValueError("counter mode must be known")
        if self.count is not None and (type(self.count) is not int or self.count < 0):
            raise ValueError("counter must be a nonnegative integer or unknown")


def drop_count(
    start_us: int,
    stop_us: int,
    samples: tuple[Sample, ...],
    *,
    scope: str,
    history_witnessed: bool | None,
) -> int | None:
    """Return the scoped count only if exact boundaries and read history are established.

    The witness must exclude resets, wraps, and any unrecorded consuming reads.
    The function does not infer the history from the end value.
    """
    if (
        type(start_us) is not int
        or type(stop_us) is not int
        or start_us >= stop_us
        or not scope.strip()
    ):
        raise ValueError("valid scope and ordered integer boundaries required")
    if (
        history_witnessed is not True
        or len(samples) < 2
        or (samples[0].time_us, samples[-1].time_us) != (start_us, stop_us)
        or any(row.scope != scope or row.mode != samples[0].mode for row in samples)
        or any(a.time_us >= b.time_us for a, b in zip(samples, samples[1:], strict=False))
    ):
        return None
    counts = [sample.count for sample in samples if sample.count is not None]
    if len(counts) != len(samples):
        return None
    if samples[0].mode == "read_reset":
        return sum(counts[1:])  # Baseline drains pre-window counts.
    if any(a > b for a, b in zip(counts, counts[1:], strict=False)):
        return None
    return counts[-1] - counts[0]
