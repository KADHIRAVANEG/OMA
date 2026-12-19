"""One-sided zero-event planning for independent, equal-exposure pilot units."""

from dataclasses import dataclass
from fractions import Fraction

MAX_UNITS = 10_000


def _probability(value: Fraction) -> None:
    if not isinstance(value, Fraction) or not 0 < value < 1:
        raise ValueError("probabilities must be exact fractions strictly between zero and one")


def _count(n: int) -> None:
    if type(n) is not int or not 1 <= n <= MAX_UNITS:
        raise ValueError(f"unit count must be between 1 and {MAX_UNITS}")


def excludes_target(n: int, target: Fraction, alpha: Fraction) -> bool:
    """At p=target, is seeing zero events no more likely than alpha?"""
    _count(n)
    _probability(target)
    _probability(alpha)
    return (1 - target) ** n <= alpha


def minimum_units(target: Fraction, alpha: Fraction) -> int | None:
    """Return the first fixed design meeting the threshold, within the tool limit."""
    _probability(target)
    _probability(alpha)
    if not excludes_target(MAX_UNITS, target, alpha):
        return None
    lo, hi = 1, MAX_UNITS
    while lo < hi:
        mid = (lo + hi) // 2
        if excludes_target(mid, target, alpha):
            hi = mid
        else:
            lo = mid + 1
    return lo


def upper_bound_ppm(n: int, alpha: Fraction) -> int:
    """Return an upward-rounded event-probability bound in parts per million."""
    _count(n)
    _probability(alpha)
    lo, hi = 1, 1_000_000
    while lo < hi:
        mid = (lo + hi) // 2
        if excludes_target(n, Fraction(mid, 1_000_000), alpha):
            hi = mid
        else:
            lo = mid + 1
    return lo


@dataclass(frozen=True)
class Plan:
    """Freeze this roster and the event definition before collection."""

    medium: str
    profile: str
    event: str
    exposure_seconds: int
    units: tuple[str, ...]
    independent_equal_exposure_basis: str | None
    target: Fraction
    alpha: Fraction

    def __post_init__(self) -> None:
        _count(len(self.units))
        if type(self.exposure_seconds) is not int or self.exposure_seconds <= 0:
            raise ValueError("require a whole, positive exposure duration")
        labels = (self.medium, self.profile, self.event, *self.units)
        if not all(isinstance(x, str) and x.strip() and x.strip() == x for x in labels):
            raise ValueError("plan and unit labels must be nonempty and canonical")
        if len(set(self.units)) != len(self.units):
            raise ValueError("duplicate planned units")
        _probability(self.target)
        _probability(self.alpha)


@dataclass(frozen=True)
class Observation:
    unit: str
    medium: str
    profile: str
    event: str
    exposure_seconds: int
    horizon_complete: bool
    event_seen: bool | None


@dataclass(frozen=True)
class Assessment:
    state: str
    planned_units: int
    missing_units: tuple[str, ...]
    incomplete_units: tuple[str, ...]
    observed_event_units: tuple[str, ...]
    upper_ppm: int | None = None


def assess(plan: Plan, observations: tuple[Observation, ...]) -> Assessment:
    by_unit = {o.unit: o for o in observations}
    if len(by_unit) != len(observations) or set(by_unit) - set(plan.units):
        raise ValueError("duplicate or unplanned observation unit")
    missing = tuple(u for u in plan.units if u not in by_unit)
    incomplete = []
    events = []
    for u in plan.units:
        if u not in by_unit:
            continue
        obs = by_unit[u]
        if type(obs.exposure_seconds) is not int or (
            obs.medium,
            obs.profile,
            obs.event,
            obs.exposure_seconds,
        ) != (plan.medium, plan.profile, plan.event, plan.exposure_seconds):
            raise ValueError(f"scope or exposure differs for {u}")
        if obs.event_seen is True:
            events.append(u)
        if obs.horizon_complete is not True or obs.event_seen is not False:
            incomplete.append(u)

    def withheld(state: str) -> Assessment:
        return Assessment(state, len(plan.units), missing, tuple(incomplete), tuple(events))

    if events:
        return withheld("observed_event_zero_only_method")
    if missing or incomplete:
        return withheld("incomplete_fixed_roster")
    if not (
        isinstance(plan.independent_equal_exposure_basis, str)
        and plan.independent_equal_exposure_basis.strip()
    ):
        return withheld("independence_not_declared")
    n = len(plan.units)
    state = (
        "target_supported_under_model"
        if excludes_target(n, plan.target, plan.alpha)
        else "zero_observed_but_underpowered"
    )
    return Assessment(state, n, (), (), (), upper_bound_ppm(n, plan.alpha))
