"""Qualify meter-owned integration independently of counter continuity."""

from dataclasses import dataclass
from fractions import Fraction

from oma.meter_counter import CounterReading, counter_energy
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


@dataclass(frozen=True)
class RangeEvidence:
    channel: str
    epoch: str
    scope: str
    source: str
    window: MeterInterval
    substitution_state: str
    full_range_record: bool | None
    clipping_excluded: bool | None
    floor_excluded: bool | None

    def __post_init__(self) -> None:
        fields = self.channel, self.epoch, self.scope, self.source
        if any(not isinstance(x, str) or not x.strip() for x in fields):
            raise ValueError("integration scope, channel, epoch and provenance are required")
        if self.substitution_state not in {"none", "bounded", "unknown"}:
            raise ValueError("substitution state must be none, bounded or unknown")
        flags = self.full_range_record, self.clipping_excluded, self.floor_excluded
        if any(type(v) is not bool and v is not None for v in flags):
            raise ValueError("evidence flags must be boolean or unknown")

    def exclusions(self) -> tuple[str, ...]:
        reasons = []
        if self.full_range_record is not True:
            reasons.append("range_record_incomplete_or_unknown")
        if self.clipping_excluded is not True:
            reasons.append("clipping_not_excluded")
        if self.floor_excluded is not True:
            reasons.append("current_floor_not_excluded")
        if self.substitution_state == "unknown":
            reasons.append("internal_substitution_not_bounded")
        return tuple(reasons)


def bound_reported(
    accepted: MeterInterval,
    start: CounterReading,
    stop: CounterReading,
    range_evidence: RangeEvidence,
    *,
    continuous: bool,
) -> tuple[Bounds | None, tuple[str, ...]]:
    """Bind range evidence to the same integration channel, epoch and accepted window."""
    reasons = list(range_evidence.exclusions())
    if range_evidence.window != accepted or (range_evidence.channel, range_evidence.epoch) != (
        start.channel,
        start.epoch,
    ):
        reasons.append("range_evidence_window_or_channel_mismatch")
    try:
        raw = counter_energy(accepted, start, stop, continuous=continuous)
    except ValueError:
        reasons.append("counter_endpoints_not_qualified")
        return None, tuple(reasons)
    if reasons:
        return None, tuple(reasons)
    return (Fraction(raw.lo), Fraction(raw.hi)), ()


@dataclass(frozen=True)
class IntegrationResult:
    status: str
    reasons: tuple[str, ...] = ()
    corrected_uj: Bounds | None = None
    additive_uj: Bounds | None = None
    accepted_window: MeterInterval | None = None
    scope: str | None = None


def qualify(
    accepted: MeterInterval,
    start: CounterReading,
    stop: CounterReading,
    range_evidence: RangeEvidence,
    substitutions: tuple[Substitution, ...],
    *,
    continuous: bool,
) -> IntegrationResult:
    raw, why = bound_reported(accepted, start, stop, range_evidence, continuous=continuous)
    reasons = list(why)
    if range_evidence.substitution_state == "bounded" and not substitutions:
        reasons.append("missing_substitution_bounds")
    if range_evidence.substitution_state == "none" and substitutions:
        reasons.append("substitutions_conflict_with_clean_status")
    correction, issues = correction_set(accepted, substitutions)
    reasons.extend(issues)
    if reasons or raw is None or correction is None:
        return IntegrationResult("unqualified", tuple(reasons))
    lo = raw[0] + correction[0]
    hi = raw[1] + correction[1]
    if hi < 0:
        return IntegrationResult(
            "unqualified", ("corrected_total_inconsistent_with_import_energy",)
        )
    status = "bounded_substitution" if substitutions else "no_substitution_reported"
    return IntegrationResult(
        status,
        corrected_uj=(max(Fraction(0), lo), hi),
        additive_uj=correction,
        accepted_window=accepted,
        scope=range_evidence.scope,
    )


def mean_power_w(result: IntegrationResult) -> Bounds | None:
    """Display an already accepted aggregate as full-window mean, never per-bin watts."""
    if result.corrected_uj is None or result.accepted_window is None:
        return None
    lo, hi = result.corrected_uj
    return lo / result.accepted_window.duration_us, hi / result.accepted_window.duration_us


def mean_difference_w(left: IntegrationResult, right: IntegrationResult) -> Bounds | None:
    """Right minus left, an arithmetic diagnostic only, not matched service evidence."""
    a, b = mean_power_w(left), mean_power_w(right)
    if a is None or b is None or left.scope != right.scope or not left.scope:
        return None
    return b[0] - a[1], b[1] - a[0]
