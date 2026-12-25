"""Conditional review of the MAX16161 local POR supplement, not rail qualification."""

from fractions import Fraction as F

# ADI MAX16161/MAX16162 Rev 4, pp. 7-8, 17-18, 22.
# Only the guaranteed falling threshold accuracy is used; rising
# hysteresis is a typical value and cannot establish guaranteed re-entry.
THRESHOLD_ERROR = F(15, 1000)
B_POLICY_MIN = F(3135, 1000)
B_POLICY_MAX = F(3465, 1000)


def falling_bounds(nominal_v: F) -> tuple[F, F]:
    if not isinstance(nominal_v, F) or not F(17, 10) <= nominal_v <= F(485, 100):
        raise ValueError("MAX16161 nominal threshold outside source range")
    if (nominal_v * 20).denominator != 1:
        raise ValueError("MAX16161 threshold nominal not on 50 mV grid")
    return nominal_v * (1 - THRESHOLD_ERROR), nominal_v * (1 + THRESHOLD_ERROR)


def pullup_limit(vcc_v: F) -> F:
    """Recommended pull-up maximum, not absolute pin stress rating."""
    if not isinstance(vcc_v, F) or not 0 <= vcc_v <= F(11, 2):
        raise ValueError("VCC outside specified state range")
    return F(18, 10) * vcc_v if vcc_v <= 2 else F(36, 10)


def pullup_within_limit(vcc_v: F, pullup_v: F) -> bool:
    if not isinstance(pullup_v, F) or pullup_v < 0:
        raise ValueError("nonnegative exact pull-up voltage required")
    return pullup_v <= pullup_limit(vcc_v)


def linear_ramp_screen(voltage_change_v: F, duration_us: int) -> tuple[F, bool, bool, bool]:
    """Ideal linear example, not a bound on any unmeasured nonlinear rail."""
    if (
        not isinstance(voltage_change_v, F)
        or voltage_change_v <= 0
        or type(duration_us) is not int
        or duration_us <= 0
    ):
        raise ValueError("positive exact linear excursion and integer duration required")
    slew_mv_us = voltage_change_v * 1000 / duration_us
    # Note 2, slower power cycles; Note 3, blackout conditions.
    # Application recommendation for large and fast transients, not
    # another guarantee or a direction-complete dynamic model.
    return (
        slew_mv_us,
        slew_mv_us > F(4, 1000),
        slew_mv_us < 10,
        slew_mv_us > 3 and voltage_change_v > F(1, 2),
    )


def main() -> None:
    for nominal in (F(3), F(315, 100), F(32, 10)):
        low, high = falling_bounds(nominal)
        print(
            f"nominal {float(nominal):.2f} V -> {float(low):.6f}..{float(high):.6f} V; "
            f"falling low covers policy={low >= B_POLICY_MIN}"
        )
    for vcc in (F(0), F(1), F(11, 6), F(2), F(33, 10), B_POLICY_MAX):
        print(
            f"VCC {float(vcc):.6f} V: VPU max {float(pullup_limit(vcc)):.6f}, "
            f"local={pullup_within_limit(vcc, vcc)}, "
            f"independent 3.3V={pullup_within_limit(vcc, F(33, 10))}"
        )
    for duration in (1_000_000, 500_000, 1000, 100):
        slew, slow_ok, blackout_ok, large_fast = linear_ramp_screen(F(33, 10), duration)
        print(
            f"3.3 V/{duration} us: {float(slew):.6f} mV/us; "
            f"slow-cycle note={slow_ok}, blackout note={blackout_ok}, "
            f"filter review={large_fast}"
        )


if __name__ == "__main__":
    main()
