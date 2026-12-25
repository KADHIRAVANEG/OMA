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
