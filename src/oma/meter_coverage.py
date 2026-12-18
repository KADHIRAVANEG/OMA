"""Explicit interval coverage for energy recorded during a pilot window."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MeterInterval:
    """Half-open support on one common clock, in integer microseconds."""

    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        if type(self.start_us) is not int or type(self.end_us) is not int:
            raise ValueError("timestamps must be integer microseconds")
        if self.start_us >= self.end_us:
            raise ValueError("start must precede end")

    @property
    def duration_us(self) -> int:
        return self.end_us - self.start_us


def find_gaps(
    window: MeterInterval, supports: tuple[MeterInterval, ...]
) -> tuple[MeterInterval, ...]:
    """Find every gap; reject overlaps and supports not wholly inside the window."""
    cursor = window.start_us
    gaps = []
    for support in supports:
        if support.start_us < window.start_us or support.end_us > window.end_us:
            raise ValueError("bin must be wholly inside the target window; cannot prorate")
        if support.start_us < cursor:
            raise ValueError("bins overlap or are out of chronological order")
        if support.start_us > cursor:
            gaps.append(MeterInterval(cursor, support.start_us))
        cursor = support.end_us
    if cursor < window.end_us:
        gaps.append(MeterInterval(cursor, window.end_us))
    return tuple(gaps)
