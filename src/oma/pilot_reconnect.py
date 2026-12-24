"""Offline same-medium reconnect controls; these do not establish media savings."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from oma.meter_counter import paired_display_resolution_w
from oma.paired_link import IntegerBounds
from oma.pilot_drift import Medium, TimedWindow
from oma.pilot_energy import average_power_w
from oma.pilot_history import LinkEvent, ObservedSpan, coverage_issues, trace_history


@dataclass(frozen=True)
class PowerChange:
    signed_lo_mw: Fraction
    signed_hi_mw: Fraction
    absolute_lo_mw: Fraction
    absolute_hi_mw: Fraction


def reconnect_power_change(
    before_energy_uj: IntegerBounds,
    before_elapsed_us: IntegerBounds,
    after_energy_uj: IntegerBounds,
    after_elapsed_us: IntegerBounds,
) -> PowerChange:
    """Bound after-minus-before average power with no cancellation assumed."""
    a, b = average_power_w(before_energy_uj, before_elapsed_us)
    c, d = average_power_w(after_energy_uj, after_elapsed_us)
    lo, hi = (c - b) * 1000, (d - a) * 1000
    return PowerChange(lo, hi, max(Fraction(0), lo, -hi), max(abs(lo), abs(hi)))


@dataclass(frozen=True)
class ShakedownBudget:
    """Requirements, not an estimate of instrument or setup uncertainty."""

    minimum_effect_mw: int
    acceptable_reconnect_mw: int

    def __post_init__(self) -> None:
        if (
            type(self.minimum_effect_mw) is not int
            or type(self.acceptable_reconnect_mw) is not int
            or not 0 < self.acceptable_reconnect_mw < self.minimum_effect_mw
        ):
            raise ValueError("reconnect ceiling must be positive and below the useful effect")


def display_preflight_mw(
    *,
    resolution_wh: Fraction,
    before_duration_us: int,
    after_duration_us: int,
) -> Fraction:
    """A design bound for nearest-rounded cumulative display, not extra measured error."""
    return 1000 * paired_display_resolution_w(
        resolution_wh,
        resolution_wh,
        copper_duration_us=before_duration_us,
        fiber_duration_us=after_duration_us,
    )


def _id(value: str) -> None:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("identifiers must be nonempty canonical strings")


@dataclass(frozen=True)
class Stratum:
    medium: Medium
    profile: str

    def __post_init__(self) -> None:
        if self.medium not in ("copper", "fiber"):
            raise ValueError("unknown medium")
        _id(self.profile)


Service = Literal["linked_idle", "qualified_load", "unknown"]


@dataclass(frozen=True)
class BenchWindow:
    window: TimedWindow
    profile: str
    setup_id: str
    boundary_id: str
    clock_id: str
    energy_uj: IntegerBounds | None
    duration_us: IntegerBounds
    service: Service

    def __post_init__(self) -> None:
        for value in (self.profile, self.setup_id, self.boundary_id, self.clock_id):
            _id(value)
        if self.service not in ("linked_idle", "qualified_load", "unknown"):
            raise ValueError("unknown service evidence type")
        nominal_us = self.window.end_us - self.window.start_us
        if not 0 < self.duration_us.lo <= nominal_us <= self.duration_us.hi:
            raise ValueError("positive elapsed-time bounds must include the declared window length")

    @property
    def stratum(self) -> Stratum:
        return Stratum(self.window.medium, self.profile)


def comparability_issues(before: BenchWindow, after: BenchWindow) -> tuple[str, ...]:
    """Qualify the same service and meter boundary before looking at power."""
    issues = []
    if before.window.run_id == after.window.run_id:
        issues.append("window_reused")
    if before.stratum != after.stratum:
        issues.append("medium_or_profile_changed")
    if (before.setup_id, before.boundary_id) != (after.setup_id, after.boundary_id):
        issues.append("setup_or_boundary_changed")
    if before.clock_id != after.clock_id:
        issues.append("clock_changed")
    if before.window.end_us > after.window.start_us:
        issues.append("windows_not_ordered")
    if before.energy_uj is None or after.energy_uj is None:
        issues.append("meter_coverage_unknown")
    for label, w in (("before", before), ("after", after)):
        expected = "linked_idle" if w.profile == "linked-idle" else "qualified_load"
        if w.service != expected:
            issues.append(f"{label}_service_unqualified")
    return tuple(issues)


@dataclass(frozen=True)
class ReconnectAttempt:
    attempt_id: str
    before: BenchWindow
    after: BenchWindow
    events: tuple[LinkEvent, ...]
    capture_span: ObservedSpan | None
    physical_reconnect_id: str | None = None

    def __post_init__(self) -> None:
        _id(self.attempt_id)
        if self.physical_reconnect_id is not None:
            _id(self.physical_reconnect_id)


def reconnect_witness(
    attempt: ReconnectAttempt, *, settling_min_us: int
) -> tuple[str | None, str | None]:
    """Locate a single declared same-medium disconnect/reconnect between the windows."""
    if type(settling_min_us) is not int or settling_min_us < 0:
        raise ValueError("settling minimum must be nonnegative integer microseconds")
    a, b = attempt.before.window, attempt.after.window
    try:
        if coverage_issues((a, b), attempt.events, attempt.capture_span):
            return None, "transition_history_incomplete"
        before, after = trace_history((a, b), attempt.events, initial=a.medium)
    except ValueError:
        return None, "transition_history_inconsistent"
    if before.overlapping_event_ids or after.overlapping_event_ids:
        return None, "transition_overlaps_observation"
    if len(after.completed_event_ids) != 1 or after.exposure != "reset":
        return None, "single_same_medium_reconnect_not_established"
    if after.event_id is None or after.event_id != attempt.physical_reconnect_id:
        return None, "physical_reconnect_not_independently_identified"
    if after.settling_us is None or after.settling_us < settling_min_us:
        return None, "post_reconnect_settling_below_minimum"
    return after.event_id, None


AttemptStatus = Literal["within_budget", "exceeds_budget", "unresolved", "unusable"]


@dataclass(frozen=True)
class AttemptResult:
    attempt_id: str
    stratum: Stratum
    status: AttemptStatus
    change: PowerChange | None
    event_id: str | None
    issues: tuple[str, ...] = ()


def assess_attempt(
    attempt: ReconnectAttempt, budget: ShakedownBudget, *, settling_min_us: int
) -> AttemptResult:
    before, after = attempt.before, attempt.after
    issue = comparability_issues(before, after)
    if issue:
        return AttemptResult(attempt.attempt_id, before.stratum, "unusable", None, None, issue)
    event_id, reason = reconnect_witness(attempt, settling_min_us=settling_min_us)
    if reason is not None:
        return AttemptResult(attempt.attempt_id, before.stratum, "unusable", None, None, (reason,))
    assert before.energy_uj is not None and after.energy_uj is not None
    change = reconnect_power_change(
        before.energy_uj, before.duration_us, after.energy_uj, after.duration_us
    )
    limit = budget.acceptable_reconnect_mw
    status: AttemptStatus = "unresolved"
    if change.absolute_hi_mw <= limit:
        status = "within_budget"
    elif change.absolute_lo_mw > limit:
        status = "exceeds_budget"
    return AttemptResult(attempt.attempt_id, before.stratum, status, change, event_id)


@dataclass(frozen=True)
class ShakedownPlan:
    strata: tuple[Stratum, ...]
    min_controls_per_stratum: int
    settling_min_us: int
    budget: ShakedownBudget
    setup_id: str
    boundary_id: str
    clock_id: str

    def __post_init__(self) -> None:
        if not self.strata or len(set(self.strata)) != len(self.strata):
            raise ValueError("declare unique required medium/profile strata")
        for medium in {s.medium for s in self.strata}:
            profiles = {s.profile for s in self.strata if s.medium == medium}
            if "linked-idle" not in profiles or len(profiles) < 2:
                raise ValueError("each medium needs a linked-idle and a loaded profile")
        if type(self.min_controls_per_stratum) is not int or self.min_controls_per_stratum < 2:
            raise ValueError("require at least two reconnect controls per stratum")
        if type(self.settling_min_us) is not int or self.settling_min_us < 0:
            raise ValueError("settling minimum must be nonnegative integer microseconds")
        for value in (self.setup_id, self.boundary_id, self.clock_id):
            _id(value)


PlanStatus = Literal["screen_pass", "rework_bench", "insufficient_evidence"]


@dataclass(frozen=True)
class StratumResult:
    stratum: Stratum
    status: PlanStatus
    usable_controls: int
    total_attempts: int
    largest_absolute_lo_mw: Fraction | None
    largest_absolute_hi_mw: Fraction | None


@dataclass(frozen=True)
class ShakedownResult:
    status: PlanStatus
    strata: tuple[StratumResult, ...]
    attempts: tuple[AttemptResult, ...]


def check_shared_transition_history(attempts: tuple[ReconnectAttempt, ...]) -> None:
    """Reconcile complete declarations for the same setup and clock before counting controls."""
    scopes: dict[tuple[str, str], dict[str, LinkEvent]] = {}
    for attempt in attempts:
        log = scopes.setdefault((attempt.before.setup_id, attempt.before.clock_id), {})
        for event in attempt.events:
            if log.setdefault(event.event_id, event) != event:
                raise ValueError("shared transition identifier has conflicting evidence")
    for log in scopes.values():
        events = sorted(log.values(), key=lambda e: (e.start_us, e.end_us))
        if any(a.end_us > b.start_us for a, b in zip(events, events[1:], strict=False)):
            raise ValueError("distinct physical transition witnesses overlap")
    for attempt in attempts:
        span = attempt.capture_span
        if span is None:
            continue
        known = scopes[(attempt.before.setup_id, attempt.before.clock_id)]
        declared = {event.event_id for event in attempt.events}
        for event in known.values():
            if (
                event.start_us < span.end_us
                and span.start_us < event.end_us
                and event.event_id not in declared
            ):
                raise ValueError(
                    "shared transition omitted from declared complete observation span"
                )


def check_control_reuse(attempts: tuple[ReconnectAttempt, ...]) -> None:
    """Do not count the same observation or physical event twice within a stratum."""
    if len({a.attempt_id for a in attempts}) != len(attempts):
        raise ValueError("duplicate attempt identifier")
    window_ids: set[str] = set()
    intervals: dict[tuple[str, str], list[tuple[int, int, str]]] = {}
    event_ids: dict[str, tuple[str, str, int, int, Medium | None]] = {}
    events_used: set[tuple[Stratum, str, str, int, int, Medium | None]] = set()
    for attempt in attempts:
        for observation in (attempt.before, attempt.after):
            w = observation.window
            if w.run_id in window_ids:
                raise ValueError("observation window identifier reused")
            window_ids.add(w.run_id)
            intervals.setdefault((observation.setup_id, observation.clock_id), []).append(
                (w.start_us, w.end_us, attempt.attempt_id)
            )
        anchor = attempt.before
        for event in attempt.events:
            if event.event_id != attempt.physical_reconnect_id:
                continue
            identity = (anchor.setup_id, anchor.clock_id, event.start_us, event.end_us, event.after)
            if event_ids.setdefault(event.event_id, identity) != identity:
                raise ValueError("one physical reconnect identifier has conflicting evidence")
            stratum_identity = (anchor.stratum, *identity)
            if stratum_identity in events_used:
                raise ValueError("physical reconnect reused within a stratum")
            events_used.add(stratum_identity)
    for windows in intervals.values():
        # Compare all active intervals, not just adjacent starts, to handle nested windows.
        active: list[tuple[int, str]] = []
        for start, end, attempt_id in sorted(windows):
            active = [(t, a) for t, a in active if t > start]
            if any(a != attempt_id for _, a in active):
                raise ValueError("observation time reused across attempts")
            active.append((end, attempt_id))
    check_shared_transition_history(attempts)


def shakedown(plan: ShakedownPlan, attempts: tuple[ReconnectAttempt, ...]) -> ShakedownResult:
    """A descriptive screen over all declared attempts, not a generalization or a ranking."""
    check_control_reuse(attempts)
    results = []
    for attempt in attempts:
        w = attempt.before
        if w.stratum not in plan.strata:
            raise ValueError("attempt outside predeclared strata")
        if (w.setup_id, w.boundary_id, w.clock_id) != (
            plan.setup_id,
            plan.boundary_id,
            plan.clock_id,
        ):
            results.append(
                AttemptResult(
                    attempt.attempt_id,
                    w.stratum,
                    "unusable",
                    None,
                    None,
                    ("attempt_does_not_match_plan",),
                )
            )
        else:
            results.append(
                assess_attempt(attempt, plan.budget, settling_min_us=plan.settling_min_us)
            )
    summary = []
    for stratum in plan.strata:
        rows = [r for r in results if r.stratum == stratum]
        changes = [r.change for r in rows if r.change is not None]
        status: PlanStatus = "insufficient_evidence"
        if any(r.status == "exceeds_budget" for r in rows):
            status = "rework_bench"
        elif len(changes) >= plan.min_controls_per_stratum and all(
            r.status == "within_budget" for r in rows
        ):
            status = "screen_pass"
        summary.append(
            StratumResult(
                stratum,
                status,
                len(changes),
                len(rows),
                max((c.absolute_lo_mw for c in changes), default=None),
                max((c.absolute_hi_mw for c in changes), default=None),
            )
        )
    overall: PlanStatus = "insufficient_evidence"
    if any(s.status == "rework_bench" for s in summary):
        overall = "rework_bench"
    elif all(s.status == "screen_pass" for s in summary):
        overall = "screen_pass"
    return ShakedownResult(overall, tuple(summary), tuple(results))
