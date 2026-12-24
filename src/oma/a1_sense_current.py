"""Conditional DC sense-tap current interval, not a physical measurement."""

from fractions import Fraction as F
from itertools import product

Bounds = tuple[F, F]


def _interval(value: Bounds, *, positive: bool = False) -> None:
    lo, hi = value
    if not all(isinstance(x, F) for x in value) or lo > hi or (positive and lo <= 0):
        raise ValueError("Ordered exact bounds required")


def tap_residual_a(
    *,
    rail_v: Bounds,
    tap_v: Bounds,
    top_ohm: Bounds,
    bottom_ohm: Bounds,
    explicitly_bounded_probe_a: Bounds,
) -> Bounds:
    """Bound current into all non-divider paths, minus an explicit probe load.

    R, voltages and probe-current intervals are independent conservative
    bounds at one operating condition. Probe attachment may change that
    condition, so this cannot translate to an unobserved unprobed state.
    """
    for interval in (rail_v, tap_v, explicitly_bounded_probe_a):
        _interval(interval)
    for interval in (top_ohm, bottom_ohm):
        _interval(interval, positive=True)
    if tap_v[0] < 0 or rail_v[0] < tap_v[1]:
        raise ValueError("Require nonnegative tap below source over the whole interval")
    values = [
        (a - t) / rt - t / rb - p
        for a, t, rt, rb, p in product(
            rail_v, tap_v, top_ohm, bottom_ohm, explicitly_bounded_probe_a
        )
    ]
    return min(values), max(values)


def within_budget(interval: Bounds, *, absolute_max_a: F) -> bool:
    _interval(interval)
    if not isinstance(absolute_max_a, F) or absolute_max_a < 0:
        raise ValueError("Nonnegative exact current budget required")
    return -absolute_max_a <= interval[0] <= interval[1] <= absolute_max_a


def example() -> dict[str, object]:
    # At nominal physical divider values, no probe or other residual current.
    top, bottom = 348000, 40200
    tap = F(".5")
    rail = tap * (1 + F(top, bottom))

    def case(tol: F, rail_error: F, tap_error: F) -> Bounds:
        return tap_residual_a(
            rail_v=(rail - rail_error, rail + rail_error),
            tap_v=(tap - tap_error, tap + tap_error),
            top_ohm=(top * (1 - tol), top * (1 + tol)),
            bottom_ohm=(bottom * (1 - tol), bottom * (1 + tol)),
            explicitly_bounded_probe_a=(F(0), F(0)),
        )

    initial = case(F(".0025"), F(0), F(0))
    calibrated = case(F(".0002"), F(".001"), F(".0002"))
    return {
        "scope": "synthetic DC measurement arithmetic, unobserved residual is zero",
        "nominal_resistor_tolerance_only_a": initial,
        "hypothetical_calibrated_resistance_and_voltage_a": calibrated,
        "initial_clears_50na_budget": within_budget(initial, absolute_max_a=F(".00000005")),
        "calibrated_clears_50na_budget": within_budget(calibrated, absolute_max_a=F(".00000005")),
        "hardware_validated": False,
    }
