"""Static probe loading on the candidate A1 monitor tap, not measurement data."""

from fractions import Fraction as F

from oma.a1_dual_window import SenseDivider


def probe_threshold_v(
    divider: SenseDivider, *, probe_min_ohm: int, probe_max_ohm: int
) -> tuple[F, F]:
    """DC threshold envelope with resistive probe to the same return."""
    if (
        type(probe_min_ohm) is not int
        or type(probe_max_ohm) is not int
        or not 0 < probe_min_ohm <= probe_max_ohm
    ):
        raise ValueError("Positive ordered probe resistance bounds required")
    lo, hi = divider.threshold_v()
    top_min = divider.top_ohm * (1 - divider.total_tolerance)
    top_max = divider.top_ohm * (1 + divider.total_tolerance)
    # At the threshold, the probe adds Vth/Rprobe to the tap draw.
    # Both terms share the Vth and top-resistance extrema because the
    # divider's validated current condition makes the slope positive.
    return (
        lo + F(".4975") * top_min / probe_max_ohm,
        hi + F(".5025") * top_max / probe_min_ohm,
    )


def required_probe_resistance_ohm(
    divider: SenseDivider, *, lowest_assumed_rail_v: F, reserve_v: F = F(0)
) -> F | None:
    """Strict lower resistance requirement for UV no-false-trip containment.

    Return None if the unprobed design itself does not preserve requested
    margin. This accounts for DC resistive loading only.
    """
    if not isinstance(lowest_assumed_rail_v, F) or not isinstance(reserve_v, F) or reserve_v < 0:
        raise ValueError("Exact rail and nonnegative reserve required")
    available = lowest_assumed_rail_v - reserve_v - divider.threshold_v()[1]
    if available <= 0:
        return None
    return F(".5025") * divider.top_ohm * (1 + divider.total_tolerance) / available


def example() -> dict[str, object]:
    uv = SenseDivider(53600)
    assumed_min = F("3.216550908")
    loaded = probe_threshold_v(uv, probe_min_ohm=9950000, probe_max_ohm=10050000)
    return {
        "scope": "conditional DC loading only",
        "unloaded_uv_v": uv.threshold_v(),
        "loaded_uv_v": loaded,
        "assumed_ideal_rx_min_v": assumed_min,
        "unloaded_margin_v": assumed_min - uv.threshold_v()[1],
        "loaded_margin_v": assumed_min - loaded[1],
        "required_probe_strict_min_ohm": required_probe_resistance_ohm(
            uv, lowest_assumed_rail_v=assumed_min
        ),
        "required_probe_strict_min_with_half_mv_reserve_ohm": required_probe_resistance_ohm(
            uv, lowest_assumed_rail_v=assumed_min, reserve_v=F(".0005")
        ),
        "hardware_validated": False,
    }
