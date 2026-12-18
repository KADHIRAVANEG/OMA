"""Exact two-sided passive optical screening, separate from the matched benchmark."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

Exact = Fraction | int


def _exact(value: Exact) -> Fraction:
    if not (type(value) is int or isinstance(value, Fraction)):
        raise ValueError("require exact finite rational quantities")
    return Fraction(value)


def _nonnegative(value: Exact) -> Fraction:
    number = _exact(value)
    if number < 0:
        raise ValueError("require a nonnegative quantity")
    return number


@dataclass(frozen=True)
class Rail:
    """An ordered numeric interval; callers distinguish dB and dBm."""

    lo: Exact
    hi: Exact

    def __post_init__(self) -> None:
        if _exact(self.lo) > _exact(self.hi):
            raise ValueError("optical interval endpoints are reversed")


@dataclass(frozen=True)
class PassivePath:
    fixed_loss_db: Rail
    loss_db_per_m: Rail

    def __post_init__(self) -> None:
        _nonnegative(self.fixed_loss_db.lo)
        _nonnegative(self.loss_db_per_m.lo)

    def loss_at(self, distance_m: Exact, *, pad_db: Rail = Rail(0, 0)) -> Rail:
        distance = _nonnegative(distance_m)
        _nonnegative(pad_db.lo)
        return Rail(
            self.fixed_loss_db.lo + self.loss_db_per_m.lo * distance + pad_db.lo,
            self.fixed_loss_db.hi + self.loss_db_per_m.hi * distance + pad_db.hi,
        )


def received_dbm(launch_dbm: Rail, loss_db: Rail) -> Rail:
    """Worst weak corner uses lowest TX and highest loss; bright corner reverses both."""
    _nonnegative(loss_db.lo)
    return Rail(launch_dbm.lo - loss_db.hi, launch_dbm.hi - loss_db.lo)


@dataclass(frozen=True)
class Receiver:
    sensitivity_dbm: Rail
    overload_limit_dbm: Rail
    weak_reserve_db: Exact = 0
    bright_reserve_db: Exact = 0

    def __post_init__(self) -> None:
        if self.sensitivity_dbm.hi > self.overload_limit_dbm.lo:
            raise ValueError("declared receiver thresholds must be consistently ordered")
        _nonnegative(self.weak_reserve_db)
        _nonnegative(self.bright_reserve_db)

    @property
    def weak_limit(self) -> Rail:
        return Rail(
            self.sensitivity_dbm.lo + self.weak_reserve_db,
            self.sensitivity_dbm.hi + self.weak_reserve_db,
        )

    @property
    def bright_limit(self) -> Rail:
        return Rail(
            self.overload_limit_dbm.lo - self.bright_reserve_db,
            self.overload_limit_dbm.hi - self.bright_reserve_db,
        )


Gate = Literal["within_declared_bounds", "outside_declared_bounds", "unresolved"]


@dataclass(frozen=True)
class RxCheck:
    received_dbm: Rail
    weak_margin_db: Rail
    bright_margin_db: Rail
    weak_gate: Gate
    bright_gate: Gate
    overall: Gate


def _gate(margin: Rail) -> Gate:
    if margin.lo >= 0:
        return "within_declared_bounds"
    if margin.hi < 0:
        return "outside_declared_bounds"
    return "unresolved"


def check_received(received: Rail, rx: Receiver) -> RxCheck:
    """Independently check weak and bright limits, not an error-rate prediction."""
    weak, bright = rx.weak_limit, rx.bright_limit
    weak_margin = Rail(received.lo - weak.hi, received.hi - weak.lo)
    bright_margin = Rail(bright.lo - received.hi, bright.hi - received.lo)
    weak_state, bright_state = _gate(weak_margin), _gate(bright_margin)
    overall: Gate = "unresolved"
    if "outside_declared_bounds" in (weak_state, bright_state) or weak.lo > bright.hi:
        overall = "outside_declared_bounds"
    elif weak_state == bright_state == "within_declared_bounds":
        overall = "within_declared_bounds"
    return RxCheck(received, weak_margin, bright_margin, weak_state, bright_state, overall)


@dataclass(frozen=True)
class GuaranteedReach:
    minimum_m: Fraction
    maximum_m: Fraction | None


def guaranteed_reach(
    launch_dbm: Rail, path: PassivePath, rx: Receiver, *, pad_db: Rail = Rail(0, 0)
) -> GuaranteedReach | None:
    """Solve both worst-case linear inequalities over nonnegative length."""
    fixed = path.loss_at(0, pad_db=pad_db)
    minimum_loss = _exact(launch_dbm.hi) - rx.bright_limit.lo - fixed.lo
    maximum_loss = _exact(launch_dbm.lo) - rx.weak_limit.hi - fixed.hi
    slow, fast = path.loss_db_per_m.lo, path.loss_db_per_m.hi
    if maximum_loss < 0 or (slow == 0 and minimum_loss > 0):
        return None
    nearest = max(Fraction(0), minimum_loss / slow) if slow > 0 else Fraction(0)
    farthest = maximum_loss / fast if fast > 0 else None
    if farthest is not None and farthest < nearest:
        return None
    return GuaranteedReach(nearest, farthest)


def guaranteed_nominal_pad(
    launch_dbm: Rail,
    path: PassivePath,
    rx: Receiver,
    *,
    distance_m: Exact,
    symmetric_tolerance_db: Exact,
) -> Rail | None:
    """Solve nominal loss choices including both tolerance extremes."""
    tolerance = _nonnegative(symmetric_tolerance_db)
    unpadded = received_dbm(launch_dbm, path.loss_at(distance_m))
    need_low = max(tolerance, unpadded.hi - rx.bright_limit.lo + tolerance)
    allow_high = unpadded.lo - rx.weak_limit.hi - tolerance
    return Rail(need_low, allow_high) if need_low <= allow_high else None


@dataclass(frozen=True)
class PadOption:
    option_id: str
    nominal_db: Exact
    tolerance_db: Exact

    def __post_init__(self) -> None:
        if not isinstance(self.option_id, str) or not self.option_id.strip():
            raise ValueError("option_id must be identified")
        tolerance = _nonnegative(self.tolerance_db)
        if _nonnegative(self.nominal_db) < tolerance:
            raise ValueError("symmetric tolerance would imply negative passive loss")

    @property
    def loss_db(self) -> Rail:
        return Rail(self.nominal_db - self.tolerance_db, self.nominal_db + self.tolerance_db)


@dataclass(frozen=True)
class PadAssessment:
    option_id: str
    pad_loss_db: Rail
    check: RxCheck


def compare_pad_options(
    launch_dbm: Rail,
    path: PassivePath,
    rx: Receiver,
    *,
    distance_m: Exact,
    candidates: tuple[PadOption, ...],
) -> tuple[PadAssessment, ...]:
    """Evaluate all named candidates without inventing a setting or ranking energy."""
    if len({c.option_id for c in candidates}) != len(candidates):
        raise ValueError("duplicate attenuation option")
    return tuple(
        PadAssessment(
            c.option_id,
            c.loss_db,
            check_received(
                received_dbm(launch_dbm, path.loss_at(distance_m, pad_db=c.loss_db)), rx
            ),
        )
        for c in candidates
    )


Metric = Literal["average_power", "modulation_amplitude"]


@dataclass(frozen=True)
class OpticalScope:
    """Operating envelope IDs refer to whole documented bounds, not point guesses."""

    metric: Metric
    wavelength_band: str
    service_profile: str
    environment_id: str
    launch_plane: str
    receive_plane: str

    def __post_init__(self) -> None:
        if self.metric not in ("average_power", "modulation_amplitude"):
            raise ValueError("unknown optical power metric")
        for value in (
            self.wavelength_band,
            self.service_profile,
            self.environment_id,
            self.launch_plane,
            self.receive_plane,
        ):
            if not isinstance(value, str) or not value or value.strip() != value:
                raise ValueError("optical scope needs canonical nonempty labels")


@dataclass(frozen=True)
class ScopedSource:
    scope: OpticalScope
    evidence_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.evidence_id, str) or not self.evidence_id.strip():
            raise ValueError("declared input bounds need a source reference")


def incompatible_scopes(
    launch: ScopedSource, path: ScopedSource, receive: ScopedSource
) -> tuple[str, ...]:
    """Refuse to combine unlike power metrics, planes, conditions or profiles."""
    issues = []
    for label, other in (("path", path), ("receiver", receive)):
        for key in (
            "metric",
            "wavelength_band",
            "service_profile",
            "environment_id",
            "launch_plane",
            "receive_plane",
        ):
            if getattr(launch.scope, key) != getattr(other.scope, key):
                issues.append(f"{label}_{key}_mismatch")
    return tuple(issues)
