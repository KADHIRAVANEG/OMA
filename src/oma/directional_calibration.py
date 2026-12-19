"""Bounded checks of a directional power model at matched delivered service."""

from dataclasses import dataclass
from fractions import Fraction

from oma.directional_mix import Bounds


def _validated_power(bounds: Bounds) -> None:
    lo, hi = bounds
    if not all(isinstance(x, Fraction) for x in bounds) or not 0 <= lo <= hi:
        raise ValueError("power bounds must be ordered nonnegative rational watts")


def _linear_box(weights: tuple[Fraction, ...], bounds: tuple[Bounds, ...]) -> Bounds:
    """Linear extrema in a rectangle; negative multipliers swap the endpoints."""
    lo = hi = Fraction(0)
    for weight, (a, b) in zip(weights, bounds, strict=True):
        lo += weight * (a if weight >= 0 else b)
        hi += weight * (b if weight >= 0 else a)
    return lo, hi


def interaction_w(idle: Bounds, ab_only: Bounds, ba_only: Bounds, duplex: Bounds) -> Bounds:
    """Bound P11 − P10 − P01 + P00, in watts, without a covariance assumption."""
    terms = idle, ab_only, ba_only, duplex
    for bound in terms:
        _validated_power(bound)
    return _linear_box(tuple(map(Fraction, (1, -1, -1, 1))), terms)


@dataclass(frozen=True)
class CalibrationPlan:
    """Predeclared traffic, pair, measurement scope and practical residual margin."""

    setup: str
    scope: str
    profile: str
    axis_ab_bps: int
    axis_ba_bps: int
    duration_us: int
    margin_w: Fraction

    def __post_init__(self) -> None:
        for label in (self.setup, self.scope, self.profile):
            if not isinstance(label, str) or not label.strip():
                raise ValueError("setup, scope and profile must be identified")
        integers = (self.axis_ab_bps, self.axis_ba_bps, self.duration_us)
        if any(type(x) is not int or x <= 0 for x in integers):
            raise ValueError("axis rates and duration must be positive integers")
        if not isinstance(self.margin_w, Fraction) or self.margin_w < 0:
            raise ValueError("practical margin must be a nonnegative rational watt value")

    def rates(self, role: str) -> tuple[Fraction, Fraction]:
        """The active directional rate is identical alone and in duplex."""
        targets = {
            "idle": (0, 0),
            "ab": (self.axis_ab_bps, 0),
            "ba": (0, self.axis_ba_bps),
            "duplex": (self.axis_ab_bps, self.axis_ba_bps),
        }
        ab, ba = targets[role]
        return Fraction(ab), Fraction(ba)


@dataclass(frozen=True)
class Sample:
    """One aligned, time-stamped aggregate, not a raw meter or counter capture."""

    role: str
    capture: str
    setup: str
    scope: str
    profile: str
    start_us: int
    stop_us: int
    ab_bits: int
    ba_bits: int
    power_w: Bounds
    complete: bool | None

    def __post_init__(self) -> None:
        for label in (self.role, self.capture, self.setup, self.scope, self.profile):
            if not isinstance(label, str) or not label.strip():
                raise ValueError("sample identity and labels must not be empty")
        if any(
            type(x) is not int for x in (self.start_us, self.stop_us, self.ab_bits, self.ba_bits)
        ):
            raise ValueError("time and delivered useful bits must be integers")
        if not 0 <= self.start_us < self.stop_us or min(self.ab_bits, self.ba_bits) < 0:
            raise ValueError("positive-duration window and nonnegative useful bits required")
        if type(self.complete) is not bool and self.complete is not None:
            raise ValueError("completeness must be true, false or unknown")
        _validated_power(self.power_w)

    @property
    def duration_us(self) -> int:
        return self.stop_us - self.start_us

    @property
    def rates_bps(self) -> tuple[Fraction, Fraction]:
        return (
            Fraction(self.ab_bits * 1_000_000, self.duration_us),
            Fraction(self.ba_bits * 1_000_000, self.duration_us),
        )


def qualify(plan: CalibrationPlan, samples: tuple[Sample, ...]) -> tuple[str, ...]:
    """Report exclusions before reading an interaction from the sample powers."""
    reasons: list[str] = []
    roles = tuple(row.role for row in samples)
    if len(samples) != 4 or set(roles) != {"idle", "ab", "ba", "duplex"}:
        reasons.append("calibration_roster_mismatch")
    if len({row.capture for row in samples}) != len(samples):
        reasons.append("duplicate_capture")
    ordered = sorted(samples, key=lambda row: row.start_us)
    if any(a.stop_us > b.start_us for a, b in zip(ordered, ordered[1:], strict=False)):
        reasons.append("overlapping_windows")
    for row in sorted(samples, key=lambda r: (r.role, r.capture, r.start_us)):
        if (row.setup, row.scope, row.profile) != (plan.setup, plan.scope, plan.profile):
            reasons.append(f"{row.role}:scope_or_profile_mismatch")
        if row.complete is not True:
            reasons.append(f"{row.role}:incomplete_or_unknown_evidence")
        if row.duration_us != plan.duration_us:
            reasons.append(f"{row.role}:duration_mismatch")
        if row.role in {"idle", "ab", "ba", "duplex"} and row.rates_bps != plan.rates(row.role):
            reasons.append(f"{row.role}:directional_service_mismatch")
    return tuple(reasons)


def residual_status(residual: Bounds, margin_w: Fraction) -> str:
    """A box inside the declared tolerance is stronger evidence than overlap."""
    lo, hi = residual
    if not all(isinstance(x, Fraction) for x in (*residual, margin_w)) or lo > hi or margin_w < 0:
        raise ValueError("residual and margin must be ordered rational watts")
    if lo > margin_w or hi < -margin_w:
        return "outside_margin"
    if -margin_w <= lo <= hi <= margin_w:
        return "within_margin"
    return "inconclusive"


@dataclass(frozen=True)
class Decision:
    status: str
    reasons: tuple[str, ...]
    residual_w: Bounds | None = None


def assess(plan: CalibrationPlan, samples: tuple[Sample, ...]) -> Decision:
    reasons = qualify(plan, samples)
    if reasons:
        return Decision("unqualified", reasons)
    rows = {row.role: row for row in samples}
    residual = interaction_w(*(rows[role].power_w for role in ("idle", "ab", "ba", "duplex")))
    return Decision(residual_status(residual, plan.margin_w), (), residual)


def interior_residual_w(
    idle: Bounds,
    ab_only: Bounds,
    ba_only: Bounds,
    held_out: Bounds,
    ab_fraction: Fraction,
    ba_fraction: Fraction,
) -> Bounds:
    """Held-out observed minus additive prediction; reuse the same idle term once."""
    if not all(isinstance(x, Fraction) and 0 < x < 1 for x in (ab_fraction, ba_fraction)):
        raise ValueError("held-out fractions must be rational and strictly interior")
    terms = idle, ab_only, ba_only, held_out
    for bound in terms:
        _validated_power(bound)
    weights = (
        ab_fraction + ba_fraction - 1,
        -ab_fraction,
        -ba_fraction,
        Fraction(1),
    )
    return _linear_box(weights, terms)


@dataclass(frozen=True)
class HoldoutPlan:
    ab_bps: int
    ba_bps: int

    def fractions(self, plan: CalibrationPlan) -> tuple[Fraction, Fraction]:
        if (
            type(self.ab_bps) is not int
            or type(self.ba_bps) is not int
            or not 0 < self.ab_bps < plan.axis_ab_bps
            or not 0 < self.ba_bps < plan.axis_ba_bps
        ):
            raise ValueError("each holdout rate must lie inside its calibration axis")
        return Fraction(self.ab_bps, plan.axis_ab_bps), Fraction(self.ba_bps, plan.axis_ba_bps)


def assess_holdout(
    plan: CalibrationPlan,
    samples: tuple[Sample, ...],
    holdout_plan: HoldoutPlan,
    holdout: Sample,
) -> Decision:
    """Check one declared interior point without using its power to fit the model."""
    a, b = holdout_plan.fractions(plan)
    reasons = list(qualify(plan, samples))
    if holdout.role != "holdout" or (holdout.setup, holdout.scope, holdout.profile) != (
        plan.setup,
        plan.scope,
        plan.profile,
    ):
        reasons.append("holdout:identity_scope_or_profile_mismatch")
    if any(row.capture == holdout.capture for row in samples):
        reasons.append("holdout:duplicate_capture")
    if any(max(r.start_us, holdout.start_us) < min(r.stop_us, holdout.stop_us) for r in samples):
        reasons.append("holdout:overlapping_window")
    if holdout.complete is not True or holdout.duration_us != plan.duration_us:
        reasons.append("holdout:incomplete_or_wrong_duration")
    if holdout.rates_bps != (Fraction(holdout_plan.ab_bps), Fraction(holdout_plan.ba_bps)):
        reasons.append("holdout:directional_service_mismatch")
    if reasons:
        return Decision("unqualified", tuple(reasons))
    rows = {row.role: row for row in samples}
    residual = interior_residual_w(
        rows["idle"].power_w, rows["ab"].power_w, rows["ba"].power_w, holdout.power_w, a, b
    )
    return Decision(residual_status(residual, plan.margin_w), (), residual)
