"""Causal bounds on a fixed B-to-A timestamp translation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stamp:
    time_us: int
    uncertainty_us: int = 0

    def __post_init__(self) -> None:
        if (
            type(self.time_us) is not int
            or type(self.uncertainty_us) is not int
            or self.uncertainty_us < 0
        ):
            raise ValueError("timestamp and nonnegative uncertainty must be integer microseconds")

    @property
    def lo(self) -> int:
        return self.time_us - self.uncertainty_us

    @property
    def hi(self) -> int:
        return self.time_us + self.uncertainty_us


def offset_bounds(a: Stamp, b: Stamp, c: Stamp, d: Stamp) -> tuple[int, int] | None:
    """Existence of a <= b+s <= c+s <= d in the four declared timestamp intervals."""
    if a.lo > d.hi or b.lo > c.hi:
        return None
    lo = a.lo - min(b.hi, c.hi)
    hi = d.hi - max(c.lo, b.lo)
    return (lo, hi) if lo <= hi else None


@dataclass(frozen=True)
class ClockIdentity:
    origin: str
    epoch: str
    source: str

    def __post_init__(self) -> None:
        if any(
            not isinstance(x, str) or not x.strip() for x in (self.origin, self.epoch, self.source)
        ):
            raise ValueError("clock origin, epoch and timestamp source are required")


@dataclass(frozen=True)
class Exchange:
    key: str
    clock_a: ClockIdentity
    clock_b: ClockIdentity
    ordered_boundary_verified: bool | None
    a: Stamp
    b: Stamp
    c: Stamp
    d: Stamp

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("exchange must have a unique marker key")
        if (
            type(self.ordered_boundary_verified) is not bool
            and self.ordered_boundary_verified is not None
        ):
            raise ValueError("causal boundary evidence must be boolean or unknown")
