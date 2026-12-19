"""Offline bounds for explicitly witnessed meter apertures and accepted windows."""

from oma.meter_coverage import MeterInterval as Span


def intersection(span: Span, other: Span) -> Span | None:
    """Intersect half-open spans without interpreting adjacent endpoints as coverage."""
    start, end = max(span.start_us, other.start_us), min(span.end_us, other.end_us)
    return Span(start, end) if start < end else None
