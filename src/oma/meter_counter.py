"""Separate path for a verified internally integrated meter counter."""

from dataclasses import dataclass
from fractions import Fraction

from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds


@dataclass(frozen=True)
class CounterReading:
    timestamp_us: int
    channel: str
    epoch: str
    total_uj: IntegerBounds

    def __post_init__(self) -> None:
        if type(self.timestamp_us) is not int:
            raise ValueError("timestamp must be integer microseconds")
        if not isinstance(self.channel, str) or not self.channel.strip():
            raise ValueError("channel must be identified")
        if not isinstance(self.epoch, str) or not self.epoch.strip():
            raise ValueError("integration epoch must be identified")


def counter_energy(
    window: MeterInterval, before: CounterReading, after: CounterReading, *, continuous: bool
) -> IntegerBounds:
    """Subtract credible same-channel endpoints; host poll gaps need not imply meter gaps."""
    if continuous is not True:
        raise ValueError("meter-owned continuity must be independently established")
    if (before.timestamp_us, after.timestamp_us) != (window.start_us, window.end_us):
        raise ValueError("counter readings must match the accepted window boundaries")
    if (before.channel, before.epoch) != (after.channel, after.epoch):
        raise ValueError("counter channel or integration epoch changed")
    if after.total_uj.hi < before.total_uj.lo:
        raise ValueError("cumulative counter decreased outside its bounds")
    return IntegerBounds(
        max(0, after.total_uj.lo - before.total_uj.hi), after.total_uj.hi - before.total_uj.lo
    )


MICROJOULES_PER_WATT_HOUR = 3_600_000_000


def rounded_wh_bounds(displayed_wh: Fraction, *, increment_wh: Fraction) -> IntegerBounds:
    """Convert a nearest-rounded Wh reading outward; resolution is not accuracy."""
    for value in (displayed_wh, increment_wh):
        if not isinstance(value, Fraction):
            raise ValueError("exact rational Wh values are required")
    if displayed_wh < 0 or increment_wh <= 0:
        raise ValueError("Wh reading must be nonnegative and increment positive")
    if (displayed_wh / increment_wh).denominator != 1:
        raise ValueError("displayed reading is not on the specified increment grid")
    half = increment_wh / 2
    lo = max(Fraction(0), displayed_wh - half) * MICROJOULES_PER_WATT_HOUR
    hi = (displayed_wh + half) * MICROJOULES_PER_WATT_HOUR
    return IntegerBounds(lo.numerator // lo.denominator, -(-hi.numerator // hi.denominator))


def paired_display_resolution_w(
    copper_increment_wh: Fraction,
    fiber_increment_wh: Fraction,
    *,
    copper_duration_us: int,
    fiber_duration_us: int,
) -> Fraction:
    """Worst-case paired average-watt error from four nearest-rounded readings alone."""
    error = Fraction(0)
    for step, duration in (
        (copper_increment_wh, copper_duration_us),
        (fiber_increment_wh, fiber_duration_us),
    ):
        if not isinstance(step, Fraction) or step <= 0:
            raise ValueError("counter increment must be a positive exact Wh value")
        if type(duration) is not int or duration <= 0:
            raise ValueError("window duration must be positive integer microseconds")
        error += step * MICROJOULES_PER_WATT_HOUR / duration
    return error


def minimum_equal_duration_us(
    copper_increment_wh: Fraction,
    fiber_increment_wh: Fraction,
    *,
    max_rounding_w: Fraction,
) -> int:
    """Invert the paired four-reading nearest-rounding budget for equal windows.

    Applies to one fixed increment per medium. The real window may need to be
    longer for settling, service or independently bounded uncertainty terms.
    """
    if not isinstance(max_rounding_w, Fraction) or max_rounding_w <= 0:
        raise ValueError("maximum rounding contribution must be positive exact watts")
    at_one_microsecond = paired_display_resolution_w(
        copper_increment_wh,
        fiber_increment_wh,
        copper_duration_us=1,
        fiber_duration_us=1,
    )
    ratio = at_one_microsecond / max_rounding_w
    return -(-ratio.numerator // ratio.denominator)
