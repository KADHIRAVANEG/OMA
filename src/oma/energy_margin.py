"""Exact practical-effect sensitivity of already qualified energy observations."""

from dataclasses import dataclass
from fractions import Fraction

PPM = 1_000_000
Exact = Fraction | int


@dataclass(frozen=True)
class EnergyBounds:
    """Positive closed bounds in picojoules per useful bit."""

    lo: Exact
    hi: Exact

    def __post_init__(self) -> None:
        for x in (self.lo, self.hi):
            if not (type(x) is int or isinstance(x, Fraction)) or x <= 0:
                raise ValueError("energy bounds must be positive exact numbers")
        if self.lo > self.hi:
            raise ValueError("energy bounds must be ordered")


def candidate_ratio(reference: EnergyBounds, candidate: EnergyBounds) -> tuple[Fraction, Fraction]:
    """Candidate/reference envelope, with no assumed correlation."""
    return Fraction(candidate.lo, reference.hi), Fraction(candidate.hi, reference.lo)
