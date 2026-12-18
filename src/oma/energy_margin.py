"""Exact practical-effect sensitivity of already qualified energy observations."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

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


MarginVerdict = Literal["established", "excluded", "unresolved"]


def relative_saving(
    reference: EnergyBounds, candidate: EnergyBounds, *, minimum_ppm: int
) -> MarginVerdict:
    """Resolve whether the candidate saves at least a predeclared positive fraction."""
    if type(minimum_ppm) is not int or not 0 < minimum_ppm < PPM:
        raise ValueError("minimum relative saving must be 1 through 999999 ppm")
    limit = Fraction(PPM - minimum_ppm, PPM)
    low, high = candidate_ratio(reference, candidate)
    if high <= limit:
        return "established"
    if low > limit:
        return "excluded"
    return "unresolved"


def candidate_saving(reference: EnergyBounds, candidate: EnergyBounds) -> tuple[Fraction, Fraction]:
    """Absolute saved picojoules per useful bit, positive when the candidate uses less."""
    return Fraction(reference.lo) - candidate.hi, Fraction(reference.hi) - candidate.lo


def absolute_saving(
    reference: EnergyBounds, candidate: EnergyBounds, *, minimum_pj_per_bit: Exact
) -> MarginVerdict:
    """Resolve a positive additive savings requirement independently of the relative one."""
    threshold = minimum_pj_per_bit
    if not (type(threshold) is int or isinstance(threshold, Fraction)) or threshold <= 0:
        raise ValueError("additive savings target must be positive and exact")
    low, high = candidate_saving(reference, candidate)
    if low >= threshold:
        return "established"
    if high < threshold:
        return "excluded"
    return "unresolved"
