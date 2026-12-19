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
