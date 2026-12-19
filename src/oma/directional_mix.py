"""Exact sensitivity to traffic direction in a provisioned bidirectional pair."""

from dataclasses import dataclass
from fractions import Fraction

type Bounds = tuple[Fraction, Fraction]


def _add(*terms: Bounds) -> Bounds:
    return sum((x[0] for x in terms), Fraction(0)), sum((x[1] for x in terms), Fraction(0))


def _scale(term: Bounds, factor: Fraction) -> Bounds:
    return term[0] * factor, term[1] * factor


@dataclass(frozen=True)
class Workload:
    """Equal per-direction useful ceilings; offered fractions of those ceilings."""

    ab: Fraction
    ba: Fraction
    useful_ceiling_per_direction_bps: int

    def __post_init__(self) -> None:
        if type(self.useful_ceiling_per_direction_bps) is not int:
            raise ValueError("useful ceiling must be an integer bit rate")
        if self.useful_ceiling_per_direction_bps <= 0:
            raise ValueError("useful ceiling must be positive")
        if not all(isinstance(v, Fraction) and 0 <= v <= 1 for v in (self.ab, self.ba)):
            raise ValueError("directional loads must be exact fractions in [0, 1]")

    @property
    def useful_rate_bps(self) -> Fraction:
        return self.useful_ceiling_per_direction_bps * (self.ab + self.ba)


@dataclass(frozen=True)
class Medium:
    """Total fixed watts for the pair, plus each direction’s full-load increment."""

    fixed_w: Bounds
    ab_increment_w: Bounds
    ba_increment_w: Bounds

    def __post_init__(self) -> None:
        for lo, hi in (self.fixed_w, self.ab_increment_w, self.ba_increment_w):
            if not isinstance(lo, Fraction) or not isinstance(hi, Fraction) or not 0 <= lo <= hi:
                raise ValueError("power intervals must be exact, nonnegative and ordered")

    def power(self, workload: Workload) -> Bounds:
        return _add(
            self.fixed_w,
            _scale(self.ab_increment_w, workload.ab),
            _scale(self.ba_increment_w, workload.ba),
        )


@dataclass(frozen=True)
class Qualification:
    """External per-direction qualification of the same provisioned service."""

    ab: bool | None
    ba: bool | None

    @property
    def passes(self) -> bool:
        return self.ab is True and self.ba is True


@dataclass(frozen=True)
class Point:
    delta_w: Bounds
    delta_j_per_bit: Bounds | None
    ranking: str


def _difference(copper: Bounds, optical: Bounds) -> Bounds:
    return optical[0] - copper[1], optical[1] - copper[0]


def _ranking(delta: Bounds) -> str:
    if delta[1] < 0:
        return "optical_lower"
    if delta[0] > 0:
        return "copper_lower"
    return "unresolved"


def compare(
    workload: Workload,
    copper: Medium,
    optical: Medium,
    copper_service: Qualification,
    optical_service: Qualification,
) -> Point:
    delta = _difference(copper.power(workload), optical.power(workload))
    if not (copper_service.passes and optical_service.passes):
        return Point(delta, None, "unqualified")
    if not workload.useful_rate_bps:
        return Point(delta, None, "idle_no_useful_bits")
    return Point(
        delta,
        _scale(delta, 1 / workload.useful_rate_bps),
        _ranking(delta),
    )
