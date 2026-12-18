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


@dataclass(frozen=True)
class BlockTiming:
    """The signed time-moment imbalance, always fiber minus copper."""

    copper_runs: int
    fiber_runs: int
    delta_minutes: Fraction
    delta_minutes_squared: Fraction


def block_timing(windows: tuple[TimedWindow, ...], *, origin_us: int) -> BlockTiming:
    """Compute moment imbalance using one equal statistical weight per run."""
    if len({window.run_id for window in windows}) != len(windows):
        raise ValueError("duplicate run_id in timing block")
    for previous, current in zip(windows[:-1], windows[1:], strict=True):
        if previous.end_us > current.start_us:
            raise ValueError("timing windows overlap or are out of order")
    copper = [time_moments(w, origin_us=origin_us) for w in windows if w.medium == "copper"]
    fiber = [time_moments(w, origin_us=origin_us) for w in windows if w.medium == "fiber"]
    if not copper or not fiber:
        raise ValueError("timing block requires windows for both media")

    def delta(moment: Literal[0, 1]) -> Fraction:
        fiber_mean = sum((row[moment] for row in fiber), start=Fraction(0)) / len(fiber)
        copper_mean = sum((row[moment] for row in copper), start=Fraction(0)) / len(copper)
        return fiber_mean - copper_mean

    return BlockTiming(len(copper), len(fiber), delta(0), delta(1))


def counterbalanced_timing(
    windows: tuple[TimedWindow, ...], *, origin_us: int, first: Medium
) -> BlockTiming:
    """Screen a predeclared ABBA/BAAB block; a missing run invalidates the block."""
    if first not in ("copper", "fiber"):
        raise ValueError("first must be copper or fiber")
    other: Medium = "fiber" if first == "copper" else "copper"
    expected = (first, other, other, first, other, first, first, other)
    if tuple(w.medium for w in windows) != expected:
        raise ValueError("expected a complete alternating ABBA/BAAB block in declared order")
    return block_timing(windows, origin_us=origin_us)


def additive_drift_bound_mw(
    imbalance: BlockTiming,
    *,
    max_linear_mw_per_minute: Fraction | int,
    max_quadratic_mw_per_minute_squared: Fraction | int,
) -> Fraction:
    """Bound bias only under shared additive drift with supplied coefficient limits.

    Both limits must be justified about the same origin used for the timing
    moments. This excludes carryover, media-dependent drift and meter error.
    """
    limits = (max_linear_mw_per_minute, max_quadratic_mw_per_minute_squared)
    if any(
        (type(limit) is not int and not isinstance(limit, Fraction)) or limit < 0
        for limit in limits
    ):
        raise ValueError("drift limits must be nonnegative exact numbers")
    return (
        abs(imbalance.delta_minutes) * max_linear_mw_per_minute
        + abs(imbalance.delta_minutes_squared) * max_quadratic_mw_per_minute_squared
    )
