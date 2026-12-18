"""Optional bounded one-way deadline analysis of retained packet observations."""

from dataclasses import dataclass
from typing import Literal


def _uint(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} requires a nonnegative integer")


@dataclass(frozen=True)
class TimeBounds:
    """Closed timestamp bounds in integer microseconds on a declared reference."""

    lo: int
    hi: int

    def __post_init__(self) -> None:
        if type(self.lo) is not int or type(self.hi) is not int or self.lo > self.hi:
            raise ValueError("time bounds must be ordered integer microseconds")


SeenState = Literal["timely", "late", "deadline_uncertain", "inconsistent"]


@dataclass(frozen=True)
class SeenDelay:
    state: SeenState
    signed_us: TimeBounds


def seen_delay(tx: TimeBounds, rx: TimeBounds, *, deadline_us: int) -> SeenDelay:
    """Use the full uncertainty rectangle and an inclusive maximum delay."""
    _uint(deadline_us, "deadline_us")
    delta = TimeBounds(rx.lo - tx.hi, rx.hi - tx.lo)
    if delta.hi < 0:
        return SeenDelay("inconsistent", delta)
    if delta.hi <= deadline_us:
        return SeenDelay("timely", delta)
    if delta.lo > deadline_us:
        return SeenDelay("late", delta)
    return SeenDelay("deadline_uncertain", delta)


def absence_establishes_miss(
    tx: TimeBounds,
    observed: TimeBounds | None,
    *,
    deadline_us: int,
    guard_us: int,
) -> bool:
    """Absence needs continuous capture through the latest possible deadline and guard."""
    _uint(deadline_us, "deadline_us")
    _uint(guard_us, "guard_us")
    if observed is None:
        return False
    return observed.lo <= tx.lo and observed.hi >= tx.hi + deadline_us + guard_us


def _label(value: str) -> None:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("expected a nonempty canonical label")


Plane = Literal["host", "wire"]


@dataclass(frozen=True)
class Basis:
    reference_id: str
    plane: Plane
    calibration_id: str | None

    def __post_init__(self) -> None:
        _label(self.reference_id)
        if self.plane not in ("host", "wire"):
            raise ValueError("timestamp plane must be host or wire")
        if self.calibration_id is not None:
            _label(self.calibration_id)


@dataclass(frozen=True)
class Stamp:
    time_us: TimeBounds
    basis: Basis


def basis_issue(basis: Basis, *, reference_id: str, plane: Plane) -> str | None:
    """Shared timestamp units do not prove synchronization or a common plane."""
    if basis.reference_id != reference_id:
        return "inconsistent_reference"
    if basis.plane != plane:
        return "inconsistent_plane"
    if basis.calibration_id is None:
        return "missing_calibration"
    return None
