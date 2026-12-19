"""Causal bounds on a fixed B-to-A timestamp translation."""

from dataclasses import dataclass

from oma.duplex_phase import Alignment


@dataclass(frozen=True)
class Stamp:
    time_us: int
    uncertainty_us: int = 0

    def __post_init__(self) -> None:
        if (
            type(self.time_us) is not int
            or type(self.uncertainty_us) is not int
            or self.uncertainty_us < 0
        ):
            raise ValueError("timestamp and nonnegative uncertainty must be integer microseconds")

    @property
    def lo(self) -> int:
        return self.time_us - self.uncertainty_us

    @property
    def hi(self) -> int:
        return self.time_us + self.uncertainty_us


def offset_bounds(a: Stamp, b: Stamp, c: Stamp, d: Stamp) -> tuple[int, int] | None:
    """Existence of a <= b+s <= c+s <= d in the four declared timestamp intervals."""
    if a.lo > d.hi or b.lo > c.hi:
        return None
    lo = a.lo - min(b.hi, c.hi)
    hi = d.hi - max(c.lo, b.lo)
    return (lo, hi) if lo <= hi else None


@dataclass(frozen=True)
class ClockIdentity:
    origin: str
    epoch: str
    source: str

    def __post_init__(self) -> None:
        if any(
            not isinstance(x, str) or not x.strip() for x in (self.origin, self.epoch, self.source)
        ):
            raise ValueError("clock origin, epoch and timestamp source are required")


@dataclass(frozen=True)
class Exchange:
    key: str
    clock_a: ClockIdentity
    clock_b: ClockIdentity
    ordered_boundary_verified: bool | None
    a: Stamp
    b: Stamp
    c: Stamp
    d: Stamp

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("exchange must have a unique marker key")
        if (
            type(self.ordered_boundary_verified) is not bool
            and self.ordered_boundary_verified is not None
        ):
            raise ValueError("causal boundary evidence must be boolean or unknown")


@dataclass(frozen=True)
class BoundResult:
    interval_us: tuple[int, int] | None
    reasons: tuple[str, ...] = ()


def intersect(
    exchanges: tuple[Exchange, ...], wanted_a: ClockIdentity, wanted_b: ClockIdentity
) -> BoundResult:
    """Intersect admissible exchanges; never average contradictions away."""
    reasons = []
    if not exchanges:
        reasons.append("no_exchanges")
    if len({x.key for x in exchanges}) != len(exchanges):
        reasons.append("duplicate_marker_identity")
    bounds = []
    for row in exchanges:
        if (row.clock_a, row.clock_b) != (wanted_a, wanted_b):
            reasons.append(f"{row.key}:clock_origin_epoch_or_source_mismatch")
        if row.ordered_boundary_verified is not True:
            reasons.append(f"{row.key}:causal_boundary_not_verified")
        result = offset_bounds(row.a, row.b, row.c, row.d)
        if result is None:
            reasons.append(f"{row.key}:incompatible_timestamp_order")
        else:
            bounds.append(result)
    if reasons:
        return BoundResult(None, tuple(reasons))
    lo, hi = max(x[0] for x in bounds), min(x[1] for x in bounds)
    return BoundResult((lo, hi)) if lo <= hi else BoundResult(None, ("disjoint_offsets",))


@dataclass(frozen=True)
class EpochPlan:
    a: ClockIdentity
    b: ClockIdentity
    start_a_us: int
    stop_a_us: int
    max_bracket_us: int
    fixed_translation_verified: bool | None

    def __post_init__(self) -> None:
        if (
            any(type(v) is not int for v in (self.start_a_us, self.stop_a_us, self.max_bracket_us))
            or self.start_a_us >= self.stop_a_us
            or self.max_bracket_us < 0
        ):
            raise ValueError("epoch requires a nonempty integer window and nonnegative bracket")
        if (
            type(self.fixed_translation_verified) is not bool
            and self.fixed_translation_verified is not None
        ):
            raise ValueError("epoch continuity must be boolean or unknown")


def qualify(plan: EpochPlan, exchanges: tuple[Exchange, ...]) -> BoundResult:
    """Require bracket markers and independent evidence that the translation stays fixed."""
    proof = intersect(exchanges, plan.a, plan.b)
    reasons = list(proof.reasons)
    if plan.fixed_translation_verified is not True:
        reasons.append("fixed_translation_unverified")
    prior = later = False
    for row in exchanges:
        if row.d.hi < plan.start_a_us:
            prior |= plan.start_a_us - row.d.lo <= plan.max_bracket_us
        elif row.a.lo >= plan.stop_a_us:
            later |= row.a.hi - plan.stop_a_us <= plan.max_bracket_us
        else:
            reasons.append(f"{row.key}:possibly_inside_accepted_window")
    if not (prior and later):
        reasons.append("no_close_verified_bracket")
    return BoundResult(None, tuple(reasons)) if reasons else proof


def phase_alignment(plan: EpochPlan, exchanges: tuple[Exchange, ...]) -> Alignment | None:
    """Pass only a qualified epoch and fixed offset through to the phase diagnostic."""
    result = qualify(plan, exchanges)
    if result.interval_us is None:
        return None
    lo, hi = result.interval_us
    witness = "causal-markers:" + ",".join(sorted(row.key for row in exchanges))
    return Alignment(plan.start_a_us, plan.stop_a_us, lo, hi, witness)
