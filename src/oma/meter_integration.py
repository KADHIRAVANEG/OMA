"""Qualify meter-owned integration independently of counter continuity."""

from dataclasses import dataclass
from fractions import Fraction

from oma.meter_coverage import MeterInterval

type Bounds = tuple[Fraction, Fraction]


def _power(bounds: Bounds) -> None:
    lo, hi = bounds
    if not all(isinstance(v, Fraction) for v in bounds) or not 0 <= lo <= hi:
        raise ValueError("power needs ordered nonnegative rational watts")


@dataclass(frozen=True)
class Substitution:
    event: str
    window: MeterInterval
    actual_w: Bounds
    inserted_w: Bounds
    source: str

    def __post_init__(self) -> None:
        if any(not isinstance(x, str) or not x.strip() for x in (self.event, self.source)):
            raise ValueError("substitution needs event identity and evidence source")
        _power(self.actual_w)
        _power(self.inserted_w)

    @property
    def correction_uj(self) -> Bounds:
        """Add actual minus already-inserted energy; W × µs gives µJ."""
        scale = self.window.duration_us
        return (
            (self.actual_w[0] - self.inserted_w[1]) * scale,
            (self.actual_w[1] - self.inserted_w[0]) * scale,
        )


def correction_set(
    accepted: MeterInterval, rows: tuple[Substitution, ...]
) -> tuple[Bounds | None, tuple[str, ...]]:
    """Sum distinct, fully contained replacement intervals only."""
    reasons = []
    if len({row.event for row in rows}) != len(rows):
        reasons.append("duplicate_substitution_identity")
    if any(
        e.window.start_us < accepted.start_us or e.window.end_us > accepted.end_us for e in rows
    ):
        reasons.append("substitution_crosses_accepted_window")
    windows = sorted((e.window for e in rows), key=lambda w: w.start_us)
    if any(a.end_us > b.start_us for a, b in zip(windows, windows[1:], strict=False)):
        reasons.append("overlapping_substitutions")
    if reasons:
        return None, tuple(reasons)
    pairs = [row.correction_uj for row in rows]
    return (
        sum((lo for lo, _ in pairs), Fraction(0)),
        sum((hi for _, hi in pairs), Fraction(0)),
    ), ()
