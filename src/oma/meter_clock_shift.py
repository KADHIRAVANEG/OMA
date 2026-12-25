"""Timing-only sensitivity for exact, fully supported piecewise power models."""

from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction as F

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval as Span


@dataclass(frozen=True)
class PowerBand:
    support: Span
    watts: F

    def __post_init__(self) -> None:
        if not isinstance(self.watts, F) or self.watts < 0:
            raise ValueError("power must be an exact nonnegative Fraction in watts")


@dataclass(frozen=True)
class ShiftArm:
    accepted: Span
    delivered_bits: int
    bands: tuple[PowerBand, ...]

    def __post_init__(self) -> None:
        if type(self.delivered_bits) is not int or self.delivered_bits <= 0:
            raise ValueError("positive exact unique delivered bits required")
        if not self.bands:
            raise ValueError("power model must not be empty")
        for left, right in zip(self.bands, self.bands[1:], strict=False):
            if left.support.end_us != right.support.start_us:
                raise ValueError("power support must be ordered, contiguous and nonoverlapping")


@dataclass(frozen=True)
class ShiftContrast:
    """Joules at the fiber bit count; <=0 meets the conditional ratio screen."""

    shared_j: tuple[F, F]
    independent_j: tuple[F, F]


class _Integral:
    def __init__(self, arm: ShiftArm, offsets: Bounds) -> None:
        self.arm = arm
        self.starts = tuple(b.support.start_us for b in arm.bands)
        if (
            self.starts[0] > arm.accepted.start_us + offsets.lower
            or arm.bands[-1].support.end_us < arm.accepted.end_us + offsets.upper
        ):
            raise ValueError("model lacks support across shifted accepted windows")
        prefix = [F(0)]
        for band in arm.bands:
            prefix.append(prefix[-1] + band.watts * band.support.duration_us)
        self.prefix = prefix

    def _at(self, time_us: int) -> F:
        i = bisect_right(self.starts, time_us) - 1
        return self.prefix[i] + self.arm.bands[i].watts * (time_us - self.starts[i])

    def energy(self, shift_us: int) -> F:
        interval = self.arm.accepted
        return (
            self._at(interval.end_us + shift_us) - self._at(interval.start_us + shift_us)
        ) / 1_000_000

    def knots(self, offsets: Bounds) -> set[int]:
        interval = self.arm.accepted
        # Between crossings of either moving edge with a model boundary,
        # energy is affine in the offset.
        return {offsets.lower, offsets.upper} | {
            edge - endpoint
            for edge in self.starts
            for endpoint in (interval.start_us, interval.end_us)
            if offsets.lower <= edge - endpoint <= offsets.upper
        }


def shift_contrast(
    copper: ShiftArm,
    fiber: ShiftArm,
    offsets_us: Bounds,
    *,
    fiber_ratio_limit: F = F(9, 10),
) -> ShiftContrast:
    """Compare shared vs independent offsets under the same signed bounds.

    Contrast = E_f - limit * E_c * B_f/B_c. Offered/accepted traffic
    windows and unique bit counts are fixed. Outputs are alternative
    deterministic timing-only envelopes; neither qualifies the service,
    proves clock continuity, or estimates calibration/model uncertainty.
    The shared envelope requires independently witnessed common offset.
    """
    if not isinstance(fiber_ratio_limit, F) or not 0 < fiber_ratio_limit <= 1:
        raise ValueError("ratio limit must be an exact Fraction in (0,1]")
    c = _Integral(copper, offsets_us)
    f = _Integral(fiber, offsets_us)
    k = fiber_ratio_limit * F(fiber.delivered_bits, copper.delivered_bits)
    ck, fk = c.knots(offsets_us), f.knots(offsets_us)
    cv = tuple(c.energy(d) for d in ck)
    if min(cv) <= 0:
        raise ValueError("positive copper baseline required throughout the offset range")
    fv = tuple(f.energy(d) for d in fk)
    joint = tuple(f.energy(d) - k * c.energy(d) for d in ck | fk)
    return ShiftContrast(
        (min(joint), max(joint)),
        (min(fv) - k * max(cv), max(fv) - k * min(cv)),
    )
