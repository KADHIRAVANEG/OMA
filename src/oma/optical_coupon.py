"""Evidence and deterministic bounds for a planned optical coupon comparison."""

from dataclasses import dataclass
from fractions import Fraction

from oma.meter_aperture import Bounds


@dataclass(frozen=True)
class OpticsSetup:
    regime: str
    wavelength_pm: int
    launch: str
    collection: str
    reference_planes: str

    def __post_init__(self) -> None:
        for label in (self.regime, self.launch, self.collection, self.reference_planes):
            if type(label) is not str or not label.strip():
                raise ValueError("all optical setup descriptions are required")
        if type(self.wavelength_pm) is not int or self.wavelength_pm <= 0:
            raise ValueError("positive integer wavelength in picometres required")


@dataclass(frozen=True)
class CouponObservation:
    setup: OpticsSetup
    trace: str
    length_mm: Bounds
    loss_mdb: Bounds

    def __post_init__(self) -> None:
        if type(self.trace) is not str or not self.trace.strip():
            raise ValueError("coupon needs a raw trace identifier")
        if self.length_mm.lower <= 0:
            raise ValueError("positive integer coupon length in millimetres required")


def verify_pair(short: CouponObservation, long: CouponObservation) -> None:
    if short.setup != long.setup:
        raise ValueError("optical setup declarations do not match")
    if short.trace == long.trace:
        raise ValueError("coupon pair cannot reuse a raw trace")
    if short.length_mm.upper >= long.length_mm.lower:
        raise ValueError("coupon length order is not established")


@dataclass(frozen=True)
class CouplingContrast:
    """Conservative long-minus-short fixed coupling difference, in mdB."""

    short_trace: str
    long_trace: str
    basis: str
    contrast_mdb: Bounds

    def verify(self, short: CouponObservation, long: CouponObservation) -> None:
        if (self.short_trace, self.long_trace) != (short.trace, long.trace):
            raise ValueError("coupling bound does not identify the ordered coupon pair")
        if not self.basis.strip() or self.basis in {short.trace, long.trace}:
            raise ValueError("coupling difference needs separately justified evidence")


def propagation_contrast(
    short: CouponObservation, long: CouponObservation, coupling: CouplingContrast | None
) -> Bounds | None:
    """Subtract the signed fixed contrast; unknown is not zero."""
    verify_pair(short, long)
    if coupling is None:
        return None
    coupling.verify(short, long)
    return Bounds(
        long.loss_mdb.lower - short.loss_mdb.upper - coupling.contrast_mdb.upper,
        long.loss_mdb.upper - short.loss_mdb.lower - coupling.contrast_mdb.lower,
    )


Slope = tuple[Fraction, Fraction]


def slope(
    short: CouponObservation, long: CouponObservation, coupling: CouplingContrast | None
) -> Slope | None:
    """Outer bounds on signed propagation loss per mm in mdB/mm."""
    delta = propagation_contrast(short, long, coupling)
    if delta is None:
        return None
    spacing = (
        long.length_mm.lower - short.length_mm.upper,
        long.length_mm.upper - short.length_mm.lower,
    )
    corners = [Fraction(n, d) for n in (delta.lower, delta.upper) for d in spacing]
    return min(corners), max(corners)


@dataclass(frozen=True)
class SlopeDecision:
    raw_mdb_per_mm: Slope | None
    restricted_mdb_per_mm: Slope | None
    status: str


def interpret(raw: Slope | None, *, assume_passive_slope: bool) -> SlopeDecision:
    """Do not let an assumption supply missing evidence or prove positivity."""
    if raw is None:
        return SlopeDecision(None, None, "unavailable")
    lower, upper = raw
    if upper < lower:
        raise ValueError("reversed slope interval")
    if assume_passive_slope and upper < 0:
        return SlopeDecision(raw, None, "contradicts_nonnegative_model")
    restricted = (max(Fraction(0), lower), upper) if assume_passive_slope else raw
    status = "strictly_positive" if lower > 0 else "positive_not_established"
    return SlopeDecision(raw, restricted, status)


def minimum_spacing_mm(
    reading_half_widths_mdb: tuple[int, int],
    coupling_half_width_mdb: int,
    target_mdb_per_mm: Fraction,
) -> int:
    """Plan exact spacing given fixed symmetric error bounds, not expected loss."""
    widths = (*reading_half_widths_mdb, coupling_half_width_mdb)
    if any(type(width) is not int or width < 0 for width in widths) or target_mdb_per_mm <= 0:
        raise ValueError("nonnegative half-widths and positive target precision required")
    required = sum(widths) / target_mdb_per_mm
    return max(1, -(-required.numerator // required.denominator))


@dataclass(frozen=True)
class Holdout:
    residual_mdb: Slope | None
    status: str


def intermediate_check(
    short: CouponObservation,
    middle: CouponObservation,
    long: CouponObservation,
    long_coupling: CouplingContrast | None,
    middle_coupling: CouplingContrast | None,
    tolerance_mdb: int,
) -> Holdout:
    """Test a predesignated interior coupon against an affine end-to-end model."""
    verify_pair(short, middle)
    verify_pair(middle, long)
    verify_pair(short, long)
    if type(tolerance_mdb) is not int or tolerance_mdb < 0:
        raise ValueError("holdout tolerance must be nonnegative integer mdB")
    if long_coupling is None or middle_coupling is None:
        return Holdout(None, "unavailable")
    long_coupling.verify(short, long)
    middle_coupling.verify(short, middle)
    if any(c.length_mm.lower != c.length_mm.upper for c in (short, middle, long)):
        return Holdout(None, "unavailable")
    t = Fraction(
        middle.length_mm.lower - short.length_mm.lower,
        long.length_mm.lower - short.length_mm.lower,
    )
    # Form the residual once so the shared short reading is not counted twice.
    a, h, b = short.loss_mdb, middle.loss_mdb, long.loss_mdb
    ba, ha = long_coupling.contrast_mdb, middle_coupling.contrast_mdb
    lower = h.lower - (1 - t) * a.upper - t * b.upper - ha.upper + t * ba.lower
    upper = h.upper - (1 - t) * a.lower - t * b.lower - ha.lower + t * ba.upper
    if upper < -tolerance_mdb or lower > tolerance_mdb:
        status = "outside_tolerance"
    elif lower >= -tolerance_mdb and upper <= tolerance_mdb:
        status = "within_tolerance"
    else:
        status = "unresolved"
    return Holdout((lower, upper), status)
