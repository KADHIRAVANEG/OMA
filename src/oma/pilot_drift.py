"""Timing diagnostics for a fixed-service copper/fiber pilot, not a hardware test."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

Medium = Literal["copper", "fiber"]
US_PER_MINUTE = 60_000_000


@dataclass(frozen=True)
class TimedWindow:
    """Half-open accepted window in microseconds on one common clock."""

    run_id: str
    medium: Medium
    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        if not isinstance(self.run_id, str) or not self.run_id.strip():
            raise ValueError("run_id must be nonempty")
        if self.medium not in ("copper", "fiber"):
            raise ValueError("medium must be copper or fiber")
        if type(self.start_us) is not int or type(self.end_us) is not int:
            raise ValueError("window timestamps must be integer microseconds")
        if self.start_us >= self.end_us:
            raise ValueError("window start must precede the end")


def time_moments(window: TimedWindow, *, origin_us: int) -> tuple[Fraction, Fraction]:
    """Return the uniform-time mean of t and t squared in minutes and minutes squared."""
    if type(origin_us) is not int:
        raise ValueError("origin must be integer microseconds")
    a = Fraction(window.start_us - origin_us, US_PER_MINUTE)
    b = Fraction(window.end_us - origin_us, US_PER_MINUTE)
    return (a + b) / 2, (a * a + a * b + b * b) / 3
