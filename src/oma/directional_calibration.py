"""Bounded checks of a directional power model at matched delivered service."""

from dataclasses import dataclass
from fractions import Fraction

from oma.directional_mix import Bounds


def _validated_power(bounds: Bounds) -> None:
    lo, hi = bounds
    if not all(isinstance(x, Fraction) for x in bounds) or not 0 <= lo <= hi:
        raise ValueError("power bounds must be ordered nonnegative rational watts")


def _linear_box(weights: tuple[Fraction, ...], bounds: tuple[Bounds, ...]) -> Bounds:
    """Linear extrema in a rectangle; negative multipliers swap the endpoints."""
    lo = hi = Fraction(0)
    for weight, (a, b) in zip(weights, bounds, strict=True):
        lo += weight * (a if weight >= 0 else b)
        hi += weight * (b if weight >= 0 else a)
    return lo, hi


def interaction_w(idle: Bounds, ab_only: Bounds, ba_only: Bounds, duplex: Bounds) -> Bounds:
    """Bound P11 − P10 − P01 + P00, in watts, without a covariance assumption."""
    terms = idle, ab_only, ba_only, duplex
    for bound in terms:
        _validated_power(bound)
    return _linear_box(tuple(map(Fraction, (1, -1, -1, 1))), terms)


@dataclass(frozen=True)
class CalibrationPlan:
    """Predeclared traffic, pair, measurement scope and practical residual margin."""

    setup: str
    scope: str
    profile: str
    axis_ab_bps: int
    axis_ba_bps: int
    duration_us: int
    margin_w: Fraction

    def __post_init__(self) -> None:
        for label in (self.setup, self.scope, self.profile):
            if not isinstance(label, str) or not label.strip():
                raise ValueError("setup, scope and profile must be identified")
        integers = (self.axis_ab_bps, self.axis_ba_bps, self.duration_us)
        if any(type(x) is not int or x <= 0 for x in integers):
            raise ValueError("axis rates and duration must be positive integers")
        if not isinstance(self.margin_w, Fraction) or self.margin_w < 0:
            raise ValueError("practical margin must be a nonnegative rational watt value")

    def rates(self, role: str) -> tuple[Fraction, Fraction]:
        """The active directional rate is identical alone and in duplex."""
        targets = {
            "idle": (0, 0),
            "ab": (self.axis_ab_bps, 0),
            "ba": (0, self.axis_ba_bps),
            "duplex": (self.axis_ab_bps, self.axis_ba_bps),
        }
        ab, ba = targets[role]
        return Fraction(ab), Fraction(ba)
