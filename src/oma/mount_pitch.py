"""Necessary-only fit screen for rigid flat plates and fixed circular pins."""

from dataclasses import dataclass
from itertools import combinations
from typing import Literal


@dataclass(frozen=True)
class Center:
    """Planar center and radial error bound, all in integer micrometres."""

    x: int
    y: int
    error: int = 0

    def __post_init__(self) -> None:
        if any(type(value) is not int for value in (self.x, self.y, self.error)):
            raise ValueError("center coordinates and error must be integer micrometres")
        if self.error < 0:
            raise ValueError("center error must be nonnegative")


@dataclass(frozen=True)
class Mount:
    """A fixed correspondence with optimistic limits on circular clearance."""

    label: str
    hole: Center
    pin: Center
    hole_diameter_upper: int
    pin_diameter_lower: int

    def __post_init__(self) -> None:
        if not self.label.strip():
            raise ValueError("mount label must not be blank")
        if any(
            type(value) is not int or value <= 0
            for value in (self.hole_diameter_upper, self.pin_diameter_lower)
        ):
            raise ValueError("diameter limits must be positive integer micrometres")

    @property
    def diameter_gap(self) -> int:
        return self.hole_diameter_upper - self.pin_diameter_lower


@dataclass(frozen=True)
class Obstruction:
    labels: tuple[str, ...]
    reason: Literal["diameter", "hole_pitch_larger", "pin_pitch_larger"]


def _pitch_squared_doubled(a: Center, b: Center) -> int:
    return 4 * ((a.x - b.x) ** 2 + (a.y - b.y) ** 2)


def _farther(a: int, b: int, allowance: int) -> bool:
    """Exact strict comparison sqrt(a) > sqrt(b) + allowance."""
    excess = a - b - allowance**2
    return excess > 0 and excess**2 > 4 * b * allowance**2


def screen_mount_pitch(mounts: tuple[Mount, ...]) -> tuple[Obstruction, ...]:
    """Return certain obstructions within the supplied geometry and bounds.

    An empty list of obstructions is not a fit result: no common rigid pose,
    full set of installed fasteners, or three-dimensional access is certified.
    """
    if not mounts or len({mount.label for mount in mounts}) != len(mounts):
        raise ValueError("supply at least one mount and use distinct labels")
    obstructions = [Obstruction((m.label,), "diameter") for m in mounts if m.diameter_gap < 0]
    for a, b in combinations((m for m in mounts if m.diameter_gap >= 0), 2):
        allowances = (
            a.diameter_gap
            + b.diameter_gap
            + 2 * (a.hole.error + b.hole.error + a.pin.error + b.pin.error)
        )
        holes = _pitch_squared_doubled(a.hole, b.hole)
        pins = _pitch_squared_doubled(a.pin, b.pin)
        if _farther(holes, pins, allowances):
            obstructions.append(Obstruction((a.label, b.label), "hole_pitch_larger"))
        elif _farther(pins, holes, allowances):
            obstructions.append(Obstruction((a.label, b.label), "pin_pitch_larger"))
    return tuple(obstructions)


@dataclass(frozen=True)
class FourMountObstruction:
    """One signed four-center vector comparison, with unambiguous labels."""

    positive: tuple[str, str]
    negative: tuple[str, str]
    reason: Literal["hole_vector_larger", "pin_vector_larger"]


def _four_vector_squared_doubled(a: Center, b: Center, c: Center, d: Center) -> int:
    """Squared length of 2 * (a + b - c - d), independent of translation."""
    return 4 * ((a.x + b.x - c.x - d.x) ** 2 + (a.y + b.y - c.y - d.y) ** 2)


def screen_four_mount_vectors(mounts: tuple[Mount, ...]) -> tuple[FourMountObstruction, ...]:
    """Additional necessary rigid-pose screen after the diameter/pitch checks.

    An empty result is not a certificate of fit or orientation. Each
    correspondence must already be established and have nonnegative
    optimistic circular clearance.
    """
    if len(mounts) < 4 or len({m.label for m in mounts}) != len(mounts):
        raise ValueError("supply at least four mounts with distinct labels")
    if any(m.diameter_gap < 0 for m in mounts):
        raise ValueError("resolve diameter obstructions before four-mount screening")
    obstructions: list[FourMountObstruction] = []
    for group in combinations(mounts, 4):
        allowance = sum(m.diameter_gap + 2 * (m.hole.error + m.pin.error) for m in group)
        a = group[0]
        # Three partitions into two pairs; reversing signs preserves norm.
        for j in (1, 2, 3):
            b = group[j]
            c, d = (m for i, m in enumerate(group) if i not in (0, j))
            holes = _four_vector_squared_doubled(a.hole, b.hole, c.hole, d.hole)
            pins = _four_vector_squared_doubled(a.pin, b.pin, c.pin, d.pin)
            positive, negative = (a.label, b.label), (c.label, d.label)
            if _farther(holes, pins, allowance):
                obstructions.append(FourMountObstruction(positive, negative, "hole_vector_larger"))
            elif _farther(pins, holes, allowance):
                obstructions.append(FourMountObstruction(positive, negative, "pin_vector_larger"))
    return tuple(obstructions)


@dataclass(frozen=True)
class SupportSite:
    """Declared fixed planar site and bounded Z height, in micrometres.

    Coordinates are exact model sites, not rounded physical measurements.
    Height error includes datum/measurement/rounding uncertainty.
    """

    label: str
    x: int
    y: int
    height: int
    height_error: int

    def __post_init__(self) -> None:
        if type(self.label) is not str or not self.label.strip():
            raise ValueError("support label required")
        if any(type(v) is not int for v in (self.x, self.y, self.height, self.height_error)):
            raise ValueError("site coordinates and heights require integer micrometres")
        if self.height_error < 0:
            raise ValueError("height error must be nonnegative")


@dataclass(frozen=True)
class SeatingCheck:
    state: Literal["obstruction", "no_obstruction", "geometry_unverified"]
    alternating_height: int | None
    maximum_alternating_height: int | None


def screen_four_support_heights(sites: tuple[SupportSite, ...], gap_upper: int) -> SeatingCheck:
    """Necessary one-sided gap check at four exact parallelogram sites A-B-C-D.

    A rigid planar underside must not penetrate the supports. Actual site
    location uncertainty or nonplanarity of the underside needs separate
    evidence; no result certifies seating.
    """
    if len(sites) != 4 or len({s.label for s in sites}) != 4:
        raise ValueError("four cyclically ordered distinct support site labels required")
    if type(gap_upper) is not int or gap_upper < 0:
        raise ValueError("nonnegative integer gap upper bound required")
    a, b, c, d = sites
    # Opposite sums must cancel in both coordinates. Noncollinear adjacent
    # edges rule out degenerate repeated sites and a zero-area parallelogram.
    area = (b.x - a.x) * (d.y - a.y) - (b.y - a.y) * (d.x - a.x)
    if a.x + c.x != b.x + d.x or a.y + c.y != b.y + d.y or area == 0:
        return SeatingCheck("geometry_unverified", None, None)

    residual = abs(a.height + c.height - b.height - d.height)
    allowance = 2 * gap_upper + sum(s.height_error for s in sites)
    return SeatingCheck(
        "obstruction" if residual > allowance else "no_obstruction", residual, allowance
    )


@dataclass(frozen=True)
class VerticalInterval:
    """Conservative vertical bounds in integer micrometres, common datum."""

    lower: int
    upper: int

    def __post_init__(self) -> None:
        if type(self.lower) is not int or type(self.upper) is not int:
            raise ValueError("vertical bounds require integer micrometres")
        if self.lower > self.upper:
            raise ValueError("vertical lower bound must not exceed upper bound")


@dataclass(frozen=True)
class LocalVerticalGap:
    state: Literal["obstruction", "clear_within_bounds", "unresolved"]
    gap_lower: int
    gap_upper: int


def screen_local_vertical_gap(
    assembly_top: VerticalInterval, opposing_bottom: VerticalInterval, required_gap: int
) -> LocalVerticalGap:
    """Check a single overlapping section, not the full assembly.

    Caller must establish XY overlap, common datum, actual configuration
    and conservative surface bounds. No result establishes thermal,
    connector mating, access or whole-enclosure qualification.
    """
    if type(required_gap) is not int or required_gap < 0:
        raise ValueError("nonnegative integer required gap required")
    lower = opposing_bottom.lower - assembly_top.upper
    upper = opposing_bottom.upper - assembly_top.lower
    if upper < required_gap:
        return LocalVerticalGap("obstruction", lower, upper)
    if lower >= required_gap:
        return LocalVerticalGap("clear_within_bounds", lower, upper)
    return LocalVerticalGap("unresolved", lower, upper)
