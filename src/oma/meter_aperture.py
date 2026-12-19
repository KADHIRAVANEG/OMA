"""Offline bounds for explicitly witnessed meter apertures and accepted windows."""

from dataclasses import dataclass
from fractions import Fraction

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


@dataclass(frozen=True)
class Aperture:
    """One identified full measurement aperture, not a host poll interval."""

    token: str
    scope: str
    span: Span
    energy_pj: Bounds
    power_uw: Bounds

    def __post_init__(self) -> None:
        if not self.token.strip() or not self.scope.strip():
            raise ValueError("aperture identity and evidence scope are required")
        allocate_energy(self.energy_pj, self.span.duration_us, self.span.duration_us, self.power_uw)

    def within(self, accepted: Span) -> tuple[Span, Bounds] | None:
        kept = intersection(self.span, accepted)
        if kept is None:
            return None
        return kept, allocate_energy(
            self.energy_pj, self.span.duration_us, kept.duration_us, self.power_uw
        )


@dataclass(frozen=True)
class Coverage:
    """Disjoint contributing apertures plus an explicit uncovered time roster."""

    accepted: Span
    observed_pj: Bounds
    uncovered: tuple[Span, ...]


def coverage(accepted: Span, scope: str, rows: tuple[Aperture, ...]) -> Coverage:
    """Reject mixed scopes, duplicates and overlapping source evidence."""
    if not scope.strip():
        raise ValueError("accepted evidence scope is required")
    seen: set[str] = set()
    gaps: list[Span] = []
    previous_end: int | None = None
    cursor = accepted.start_us
    lower = upper = 0
    for row in sorted(rows, key=lambda item: item.span.start_us):
        if row.scope != scope:
            raise ValueError("aperture does not match accepted evidence scope")
        if row.token in seen:
            raise ValueError("duplicate aperture identity")
        if previous_end is not None and row.span.start_us < previous_end:
            raise ValueError("overlapping source apertures")
        seen.add(row.token)
        previous_end = row.span.end_us
        projected = row.within(accepted)
        if projected is None:
            continue
        span, part = projected
        if cursor < span.start_us:
            gaps.append(Span(cursor, span.start_us))
        cursor = span.end_us
        lower += part.lower
        upper += part.upper
    if cursor < accepted.end_us:
        gaps.append(Span(cursor, accepted.end_us))
    return Coverage(accepted, Bounds(lower, upper), tuple(gaps))


def full_window_energy(result: Coverage, uncovered_power_uw: Bounds | None = None) -> Bounds | None:
    """No full-window estimate without a separately supported gap envelope."""
    gap_us = sum(span.duration_us for span in result.uncovered)
    if not gap_us:
        return result.observed_pj
    if uncovered_power_uw is None:
        return None
    return Bounds(
        result.observed_pj.lower + gap_us * uncovered_power_uw.lower,
        result.observed_pj.upper + gap_us * uncovered_power_uw.upper,
    )


def full_window_mean_uw(
    result: Coverage, uncovered_power_uw: Bounds | None = None
) -> tuple[Fraction, Fraction] | None:
    """Divide by the accepted duration, not the sum of aperture durations."""
    total = full_window_energy(result, uncovered_power_uw)
    if total is None:
        return None
    duration = result.accepted.duration_us
    return Fraction(total.lower, duration), Fraction(total.upper, duration)
