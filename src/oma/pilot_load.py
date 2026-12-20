"""Offline admission checks for a single fixed-profile power versus load line."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from oma.meter_aperture import Bounds


@dataclass(frozen=True)
class Setup:
    """Identifiers for one declared link, traffic shape, and power reference plane."""

    link: str
    phy: str
    pacing: str
    traffic_mix: str
    meter_scope: str
    clock_epoch: str

    def __post_init__(self) -> None:
        if any(
            not name.strip()
            for name in (
                self.link,
                self.phy,
                self.pacing,
                self.traffic_mix,
                self.meter_scope,
                self.clock_epoch,
            )
        ):
            raise ValueError("all setup evidence labels are required")


@dataclass(frozen=True)
class Observation:
    """Power and useful delivered load from the same prequalified capture."""

    capture: str
    setup: Setup
    window_us: Bounds
    rate_bps: Bounds
    power_uw: Bounds
    qualified: bool

    def __post_init__(self) -> None:
        if not self.capture.strip() or type(self.qualified) is not bool:
            raise ValueError("capture ID and explicit qualification are required")
        if self.window_us.lower < 0 or self.window_us.lower == self.window_us.upper:
            raise ValueError("expected a positive-duration capture window")
        if self.rate_bps.lower < 0 or self.power_uw.lower < 0:
            raise ValueError("rate and total measured power must be nonnegative")


def same_run(*readings: Observation) -> bool:
    """Fail closed on unqualified, reused, overlapping, or cross-configuration inputs."""
    if not readings:
        return False
    setup = readings[0].setup
    if not all(reading.qualified and reading.setup == setup for reading in readings):
        return False
    if len({reading.capture for reading in readings}) != len(readings):
        return False
    ordered = sorted(readings, key=lambda reading: reading.window_us.lower)
    return all(
        a.window_us.upper <= b.window_us.lower for a, b in zip(ordered, ordered[1:], strict=False)
    )


def interior_weight(low: Bounds, middle: Bounds, high: Bounds) -> tuple[Fraction, Fraction] | None:
    """Exact weight limits over separated rate intervals, never extrapolating."""
    if not low.upper < middle.lower <= middle.upper < high.lower:
        return None
    return (
        Fraction(middle.lower - low.upper, high.upper - low.upper),
        Fraction(middle.upper - low.lower, high.lower - low.lower),
    )


def prediction(
    low: Observation, middle: Observation, high: Observation
) -> tuple[Fraction, Fraction] | None:
    """Endpoint interpolation using positive weights and independent box bounds."""
    if not same_run(low, middle, high):
        return None
    weights = interior_weight(low.rate_bps, middle.rate_bps, high.rate_bps)
    if weights is None:
        return None
    lower = min((1 - w) * low.power_uw.lower + w * high.power_uw.lower for w in weights)
    upper = max((1 - w) * low.power_uw.upper + w * high.power_uw.upper for w in weights)
    return lower, upper


@dataclass(frozen=True)
class Check:
    classification: Literal["within_tolerance", "inconsistent", "unresolved", "not_qualified"]
    predicted_uw: tuple[Fraction, Fraction] | None
    residual_uw: tuple[Fraction, Fraction] | None


def check(low: Observation, middle: Observation, high: Observation, limit_uw: int) -> Check:
    """Compare observed minus predicted power against a fixed symmetric tolerance."""
    if type(limit_uw) is not int or limit_uw < 0:
        raise ValueError("tolerance must be a nonnegative integer")
    predicted = prediction(low, middle, high)
    if predicted is None:
        return Check("not_qualified", None, None)
    residual = (middle.power_uw.lower - predicted[1], middle.power_uw.upper - predicted[0])
    lo, hi = residual
    if hi < -limit_uw or lo > limit_uw:
        return Check("inconsistent", predicted, residual)
    if -limit_uw <= lo <= hi <= limit_uw:
        return Check("within_tolerance", predicted, residual)
    return Check("unresolved", predicted, residual)


def check_roster(
    low: Observation,
    high: Observation,
    planned: tuple[str, ...],
    observed: tuple[Observation, ...],
    limit_uw: int,
) -> dict[str, Check]:
    """Retain every predeclared test; missing is not a compatible result."""
    if (
        not planned
        or any(not item.strip() for item in planned)
        or len(set(planned)) != len(planned)
    ):
        raise ValueError("expected a nonempty unique holdout roster")
    indexed = {item.capture: item for item in observed}
    if (
        len(indexed) != len(observed)
        or not indexed.keys() <= set(planned)
        or low.capture in planned
        or high.capture in planned
    ):
        raise ValueError("holdout captures must uniquely match the declared roster")
    if type(limit_uw) is not int or limit_uw < 0:
        raise ValueError("tolerance must be a nonnegative integer")
    # Globally prohibit double-use of time rather than selecting a convenient subset.
    ordered = sorted((low, high, *observed), key=lambda item: item.window_us.lower)
    if any(
        a.window_us.upper > b.window_us.lower for a, b in zip(ordered, ordered[1:], strict=False)
    ):
        raise ValueError("reused capture time in holdout roster")
    return {
        item: check(low, indexed[item], high, limit_uw)
        if item in indexed
        else Check("not_qualified", None, None)
        for item in planned
    }
