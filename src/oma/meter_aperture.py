"""Offline bounds for explicitly witnessed meter apertures and accepted windows."""

from dataclasses import dataclass

from oma.meter_coverage import MeterInterval as Span


def intersection(span: Span, other: Span) -> Span | None:
    """Intersect half-open spans without interpreting adjacent endpoints as coverage."""
    start, end = max(span.start_us, other.start_us), min(span.end_us, other.end_us)
    return Span(start, end) if start < end else None


@dataclass(frozen=True)
class Bounds:
    """Closed signed integer bounds, with units defined by the calling field."""

    lower: int
    upper: int

    def __post_init__(self) -> None:
        if type(self.lower) is not int or type(self.upper) is not int or self.lower > self.upper:
            raise ValueError("bounds require ordered integers")


def allocate_energy(total_pj: Bounds, full_us: int, kept_us: int, power_uw: Bounds) -> Bounds:
    """Project one aperture energy interval onto an overlap without assuming flat power."""
    if (
        type(full_us) is not int
        or type(kept_us) is not int
        or not 0 <= kept_us <= full_us
        or full_us <= 0
    ):
        raise ValueError("invalid aperture and retained durations")
    omitted_us = full_us - kept_us
    lower = max(power_uw.lower * kept_us, total_pj.lower - power_uw.upper * omitted_us)
    upper = min(power_uw.upper * kept_us, total_pj.upper - power_uw.lower * omitted_us)
    if lower > upper:
        raise ValueError("aperture energy conflicts with the power envelope")
    return Bounds(lower, upper)
