"""Exact practical-effect sensitivity of already qualified energy observations."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from oma.paired_link import PairedDecision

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


@dataclass(frozen=True)
class PracticalCheck:
    relative: MarginVerdict
    absolute: MarginVerdict

    @property
    def together(self) -> MarginVerdict:
        """Both screens are monotone in the same two energy corners."""
        statuses = (self.relative, self.absolute)
        if "excluded" in statuses:
            return "excluded"
        if statuses == ("established", "established"):
            return "established"
        return "unresolved"


def practical_check(
    reference: EnergyBounds,
    candidate: EnergyBounds,
    *,
    minimum_ppm: int,
    minimum_pj_per_bit: Exact,
) -> PracticalCheck:
    """Keep the stated multiplicative and additive floors independently visible."""
    return PracticalCheck(
        relative_saving(reference, candidate, minimum_ppm=minimum_ppm),
        absolute_saving(reference, candidate, minimum_pj_per_bit=minimum_pj_per_bit),
    )


def practical_for_pair(
    decision: PairedDecision,
    *,
    candidate: Literal["copper", "optical"],
    minimum_ppm: int,
    minimum_pj_per_bit: Exact,
) -> PracticalCheck | None:
    """Never add a practical ranking where paired service or energy was withheld."""
    if candidate not in ("copper", "optical"):
        raise ValueError("candidate must be copper or optical")
    cu, op = decision.copper_pj_per_bit, decision.optical_pj_per_bit
    if decision.outcome == "not_comparable" or decision.reasons or cu is None or op is None:
        return None
    ref_pair, candidate_pair = (cu, op) if candidate == "optical" else (op, cu)
    return practical_check(
        EnergyBounds(*ref_pair),
        EnergyBounds(*candidate_pair),
        minimum_ppm=minimum_ppm,
        minimum_pj_per_bit=minimum_pj_per_bit,
    )


def as_run_power_ratio(
    reference: EnergyBounds,
    candidate: EnergyBounds,
    *,
    verified_rate_tolerance_ppm: int,
) -> tuple[Fraction, Fraction]:
    """Bound as-run watts when an independent gate proves both directional rate ratios.

    The bound is not a prediction at a common offered load or a counterfactual power curve.
    """
    t = verified_rate_tolerance_ppm
    if type(t) is not int or not 0 <= t < PPM:
        raise ValueError("verified rate tolerance must be 0 through 999999 ppm")
    match = Fraction(PPM - t, PPM)
    lo, hi = candidate_ratio(reference, candidate)
    return lo * match, hi / match


@dataclass(frozen=True)
class QualifiedBlock:
    """One prespecified block at the same documented service and measurement boundary."""

    block_id: str
    reference: EnergyBounds
    candidate: EnergyBounds

    def __post_init__(self) -> None:
        if not isinstance(self.block_id, str) or not self.block_id.strip():
            raise ValueError("block identifier must be nonempty")


def _block_savings(blocks: tuple[QualifiedBlock, ...]) -> tuple[tuple[Fraction, Fraction], ...]:
    if not blocks:
        raise ValueError("at least one qualified block is required")
    if len({block.block_id for block in blocks}) != len(blocks):
        raise ValueError("block identifiers must be distinct")
    return tuple(candidate_saving(b.reference, b.candidate) for b in blocks)


def mean_block_savings(blocks: tuple[QualifiedBlock, ...]) -> tuple[Fraction, Fraction]:
    """Equal-block-weight descriptive bounds, not a confidence interval or pooled energy."""
    savings = _block_savings(blocks)
    return (
        sum((lo for lo, _ in savings), Fraction(0)) / len(savings),
        sum((hi for _, hi in savings), Fraction(0)) / len(savings),
    )


def block_influence(
    blocks: tuple[QualifiedBlock, ...],
) -> tuple[tuple[str, Fraction, Fraction], ...]:
    """Show every leave-one-block-out bound, without selecting a favorable subset."""
    if len(blocks) < 2:
        raise ValueError("at least two blocks are needed for influence analysis")
    savings = _block_savings(blocks)
    lo_sum = sum((lo for lo, _ in savings), Fraction(0))
    hi_sum = sum((hi for _, hi in savings), Fraction(0))
    n = len(blocks) - 1
    return tuple(
        (block.block_id, (lo_sum - lo) / n, (hi_sum - hi) / n)
        for block, (lo, hi) in zip(blocks, savings, strict=True)
    )
