"""Screen comparable service in paired copper and optical bench observations."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

MICROS_PER_SECOND = 1_000_000
PICOJOULES_PER_MICROJOULE = 1_000_000


@dataclass(frozen=True)
class IntegerBounds:
    """Closed integer bounds. No probability or independence is assumed."""

    lo: int
    hi: int

    def __post_init__(self) -> None:
        if type(self.lo) is not int or type(self.hi) is not int or not 0 <= self.lo <= self.hi:
            raise ValueError("bounds must be ordered nonnegative integers")


@dataclass(frozen=True)
class Observation:
    """Unique delivered payload bits per direction in one measured window.

    service_qualified is an independent decision covering traffic correctness,
    time alignment and the prespecified service/error criterion.
    """

    elapsed_us: int
    forward_bits: IntegerBounds
    reverse_bits: IntegerBounds
    service_qualified: bool
    elapsed_bounds_us: IntegerBounds | None = None

    def __post_init__(self) -> None:
        if type(self.elapsed_us) is not int or self.elapsed_us <= 0:
            raise ValueError("elapsed_us must be a positive integer")
        if self.elapsed_bounds_us is not None:
            bounds = self.elapsed_bounds_us
            if not isinstance(bounds, IntegerBounds):
                raise ValueError("elapsed_bounds_us must be IntegerBounds")
            if not 0 < bounds.lo <= self.elapsed_us <= bounds.hi:
                raise ValueError("elapsed bounds must be positive and contain elapsed_us")
        if type(self.service_qualified) is not bool:
            raise ValueError("service_qualified must be boolean")


def _rate_bounds(observation: Observation, delivered: IntegerBounds) -> tuple[Fraction, Fraction]:
    duration = observation.elapsed_bounds_us or IntegerBounds(
        observation.elapsed_us, observation.elapsed_us
    )
    return (
        Fraction(delivered.lo * MICROS_PER_SECOND, duration.hi),
        Fraction(delivered.hi * MICROS_PER_SECOND, duration.lo),
    )


@dataclass(frozen=True)
class DirectionalRates:
    """Exact loaded service bounds and the worst smaller/larger rate ratio."""

    direction: Literal["forward", "reverse"]
    copper_bps: tuple[Fraction, Fraction]
    optical_bps: tuple[Fraction, Fraction]

    @property
    def match_floor(self) -> Fraction | None:
        cu_lo, cu_hi = self.copper_bps
        op_lo, op_hi = self.optical_bps
        if cu_hi == 0 or op_hi == 0:
            return None
        return min(cu_lo / op_hi, op_lo / cu_hi)


def directional_rates(
    copper: Observation, optical: Observation
) -> tuple[DirectionalRates, DirectionalRates]:
    """Expose per-direction bounds without asserting independent service checks passed."""
    return (
        DirectionalRates(
            "forward",
            _rate_bounds(copper, copper.forward_bits),
            _rate_bounds(optical, optical.forward_bits),
        ),
        DirectionalRates(
            "reverse",
            _rate_bounds(copper, copper.reverse_bits),
            _rate_bounds(optical, optical.reverse_bits),
        ),
    )


def qualification(
    copper: Observation,
    optical: Observation,
    *,
    minimum_bps: int,
    tolerance_ppm: int,
) -> tuple[str, ...]:
    """Return every reason the pair must not be used for an energy comparison.

    The smaller divided by the larger directional rate must be at least
    1 - tolerance_ppm / 1e6 throughout the supplied bounds.
    """
    if type(minimum_bps) is not int or minimum_bps <= 0:
        raise ValueError("minimum_bps must be a positive integer")
    if type(tolerance_ppm) is not int or not 0 <= tolerance_ppm < MICROS_PER_SECOND:
        raise ValueError("tolerance_ppm must be an integer from 0 through 999999")

    reasons = []
    if not copper.service_qualified:
        reasons.append("copper_service_unqualified")
    if not optical.service_qualified:
        reasons.append("optical_service_unqualified")
    required_ratio = Fraction(MICROS_PER_SECOND - tolerance_ppm, MICROS_PER_SECOND)
    for rates in directional_rates(copper, optical):
        cu_lo, cu_hi = rates.copper_bps
        op_lo, op_hi = rates.optical_bps
        if cu_lo < minimum_bps or op_lo < minimum_bps:
            reasons.append(f"{rates.direction}_below_minimum_rate")
        if cu_lo < required_ratio * op_hi or op_lo < required_ratio * cu_hi:
            reasons.append(f"{rates.direction}_rates_not_matched")
    return tuple(reasons)


@dataclass(frozen=True)
class PairedDecision:
    outcome: Literal["not_comparable", "optical_lower", "copper_lower", "unresolved"]
    reasons: tuple[str, ...]
    copper_pj_per_bit: tuple[Fraction, Fraction] | None = None
    optical_pj_per_bit: tuple[Fraction, Fraction] | None = None


def _energy_per_bit(
    observation: Observation, energy_uj: IntegerBounds
) -> tuple[Fraction, Fraction]:
    delivered_lo = observation.forward_bits.lo + observation.reverse_bits.lo
    delivered_hi = observation.forward_bits.hi + observation.reverse_bits.hi
    return (
        Fraction(energy_uj.lo * PICOJOULES_PER_MICROJOULE, delivered_hi),
        Fraction(energy_uj.hi * PICOJOULES_PER_MICROJOULE, delivered_lo),
    )


def compare(
    copper: Observation,
    optical: Observation,
    *,
    copper_energy_uj: IntegerBounds,
    optical_energy_uj: IntegerBounds,
    minimum_bps: int,
    tolerance_ppm: int,
) -> PairedDecision:
    """Compare conservative loaded-energy intervals after service qualification.

    Energies must span the same windows as delivered bits, using an equivalent
    boundary that covers both endpoints. Touching intervals do not rank.
    """
    reasons = qualification(copper, optical, minimum_bps=minimum_bps, tolerance_ppm=tolerance_ppm)
    if copper_energy_uj.lo == 0 or optical_energy_uj.lo == 0:
        reasons += ("nonpositive_energy_lower_bound",)
    if reasons:
        return PairedDecision("not_comparable", reasons)
    cu = _energy_per_bit(copper, copper_energy_uj)
    op = _energy_per_bit(optical, optical_energy_uj)
    outcome: Literal["optical_lower", "copper_lower", "unresolved"] = "unresolved"
    if op[1] < cu[0]:
        outcome = "optical_lower"
    elif cu[1] < op[0]:
        outcome = "copper_lower"
    return PairedDecision(outcome, (), cu, op)
