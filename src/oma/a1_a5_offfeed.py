"""A1 candidate A5 divider cross-feed budget, not measured power-off behavior."""

import json
from fractions import Fraction as F

from oma.a1_dual_window import SenseDivider, window_report


def positive_top_feed_a(dividers: tuple[SenseDivider, ...], rail_max_v: F) -> F:
    """Cap all feed through intact top resistors if every tap stays nonnegative.

    This does not establish how much of that current reaches another rail,
    any clamp behavior, or current through other paths.
    """
    if not isinstance(rail_max_v, F) or rail_max_v <= 0 or not dividers:
        raise ValueError("Positive exact source bound and at least one divider required")
    return sum((rail_max_v / (d.top_ohm * (1 - d.total_tolerance)) for d in dividers), F(0))


def conditional_off_envelope(
    *, top_feed_a: F, other_feed_a: F, bleed_max_ohm: F, off_limit_v: F
) -> dict[str, F | bool]:
    """Worst equilibrium of one otherwise unpowered resistive node.

    Assumes bounded nonnegative current feed into the same node, intact bleed,
    no additional source, no storage/initial transient, and named limits.
    """
    if (
        not all(isinstance(x, F) for x in (top_feed_a, other_feed_a, bleed_max_ohm, off_limit_v))
        or min(top_feed_a, other_feed_a) < 0
        or min(bleed_max_ohm, off_limit_v) <= 0
    ):
        raise ValueError("Nonnegative exact currents and positive resistance/limit required")
    voltage = (top_feed_a + other_feed_a) * bleed_max_ohm
    other_budget = off_limit_v / bleed_max_ohm - top_feed_a
    return {
        "top_feed_max_a": top_feed_a,
        "other_feed_assumed_a": other_feed_a,
        "equilibrium_upper_v": voltage,
        "strict_other_feed_ceiling_a": other_budget,
        "inside_off_limit_conditionally": voltage < off_limit_v,
        "hardware_validated": False,
    }


def comparison() -> dict[str, object]:
    earlier = (SenseDivider(86600), SenseDivider(93100))
    # E192 candidate values. Total divider current acceptance includes
    # comparator and board loading; do not infer it from the resistor range.
    higher = (
        SenseDivider(348000, 40200, current_bound_a=F("0.00000005")),
        SenseDivider(374000, 40200, current_bound_a=F("0.00000005")),
    )
    rail_max = F("5.25")
    result = {}
    for label, dividers in (("earlier", earlier), ("higher_impedance", higher)):
        feed = positive_top_feed_a(dividers, rail_max)
        result[label] = {
            "divider_thresholds": window_report(
                *dividers,
                allowed_min_v=F("4.75"),
                allowed_max_v=rail_max,
                assumed_min_v=F("4.90"),
                assumed_max_v=F("5.08"),
            ),
            "conditional_off_zero_other_feed": conditional_off_envelope(
                top_feed_a=feed, other_feed_a=F(0), bleed_max_ohm=F(2222), off_limit_v=F(".1")
            ),
            "conditional_off_10ua_other_feed": conditional_off_envelope(
                top_feed_a=feed,
                other_feed_a=F(".00001"),
                bleed_max_ohm=F(2222),
                off_limit_v=F(".1"),
            ),
            "conditional_off_20ua_other_feed": conditional_off_envelope(
                top_feed_a=feed,
                other_feed_a=F(".00002"),
                bleed_max_ohm=F(2222),
                off_limit_v=F(".1"),
            ),
        }
    return {
        "scope": "conditional static source resistances and single-node feed bound",
        "candidates": result,
        "hardware_validated": False,
    }


if __name__ == "__main__":

    def serialize(value: object) -> float:
        if isinstance(value, F):
            return float(value)
        raise TypeError("Unsupported value")

    print(json.dumps(comparison(), indent=2, default=serialize))
