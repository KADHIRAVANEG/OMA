"""Bounded checks of a directional power model at matched delivered service."""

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
