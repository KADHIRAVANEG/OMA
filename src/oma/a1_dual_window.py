"""Static adjustable dual-window monitor candidate for A1.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class SenseDivider:
    """Independent total resistance and signed sense current enclosure."""

    top_ohm: int
    bottom_ohm: int = 10_000
    total_tolerance: F = F(1, 400)
    current_bound_a: F = F(1, 10_000_000)

    def __post_init__(self) -> None:
        if (
            type(self.top_ohm) is not int
            or type(self.bottom_ohm) is not int
            or min(self.top_ohm, self.bottom_ohm) <= 0
            or not isinstance(self.total_tolerance, F)
            or not 0 <= self.total_tolerance < 1
            or not isinstance(self.current_bound_a, F)
            or self.current_bound_a < 0
        ):
            raise ValueError("Positive integer resistances and exact nonnegative bounds required")

    def threshold_v(self) -> tuple[F, F]:
        """ADJ comparator 497.5..502.5 mV; KCL includes signed input current."""
        if self.current_bound_a >= F(995, 2000) / (self.bottom_ohm * (1 + self.total_tolerance)):
            raise ValueError("Divider current bound too large for this positive threshold model")
        # Affine in reference and bias; for fixed reference/bias/other resistance,
        # monotone in each remaining resistance. All extrema occur at endpoints.
        values = [
            ref * (1 + top / bottom) + current * top
            for ref, top, bottom, current in product(
                (F(995, 2000), F(1005, 2000)),
                (
                    self.top_ohm * (1 - self.total_tolerance),
                    self.top_ohm * (1 + self.total_tolerance),
                ),
                (
                    self.bottom_ohm * (1 - self.total_tolerance),
                    self.bottom_ohm * (1 + self.total_tolerance),
                ),
                (-self.current_bound_a, self.current_bound_a),
            )
        ]
        return min(values), max(values)

    def source_current_max_a(self, rail_max_v: F) -> F:
        """DC sense-divider draw including bounded input current at the stated rail."""
        if not isinstance(rail_max_v, F) or rail_max_v <= 0:
            raise ValueError("Positive exact rail voltage required")
        values = [
            (rail_max_v + current * bottom) / (top + bottom)
            for top, bottom, current in product(
                (
                    self.top_ohm * (1 - self.total_tolerance),
                    self.top_ohm * (1 + self.total_tolerance),
                ),
                (
                    self.bottom_ohm * (1 - self.total_tolerance),
                    self.bottom_ohm * (1 + self.total_tolerance),
                ),
                (-self.current_bound_a, self.current_bound_a),
            )
        ]
        return max(values)


def window_report(
    uv: SenseDivider,
    ov: SenseDivider,
    *,
    allowed_min_v: F,
    allowed_max_v: F,
    assumed_min_v: F,
    assumed_max_v: F,
) -> dict[str, object]:
    """Strict conditional threshold coverage, not dynamic supervisor qualification."""
    if not allowed_min_v <= assumed_min_v <= assumed_max_v <= allowed_max_v:
        raise ValueError("Assumed steady range must lie in allowed rail policy")
    low, high = uv.threshold_v(), ov.threshold_v()
    return {
        "uv_threshold_v": low,
        "ov_threshold_v": high,
        "static_trip_guarded": allowed_min_v < low[0] and high[1] < allowed_max_v,
        "assumed_range_inside_all_thresholds": low[1] < assumed_min_v and assumed_max_v < high[0],
        "divider_draw_max_a": uv.source_current_max_a(allowed_max_v)
        + ov.source_current_max_a(allowed_max_v),
        "hardware_validated": False,
    }


def candidate() -> dict[str, object]:
    return {
        "scope": "conditional static thresholds and assumed sense current limits",
        "a5": window_report(
            SenseDivider(86600),
            SenseDivider(93100),
            allowed_min_v=F("4.75"),
            allowed_max_v=F("5.25"),
            assumed_min_v=F("4.90"),
            assumed_max_v=F("5.08"),
        ),
        "rx3v3": window_report(
            SenseDivider(53600),
            SenseDivider(58298),
            allowed_min_v=F("3.135"),
            allowed_max_v=F("3.465"),
            assumed_min_v=F("3.216550908"),
            assumed_max_v=F("3.339397092"),
        ),
        "hardware_validated": False,
    }


if __name__ == "__main__":
    import json

    def serialize(value: object) -> float:
        if isinstance(value, F):
            return float(value)
        raise TypeError("Unsupported value")

    print(json.dumps(candidate(), indent=2, default=serialize))
