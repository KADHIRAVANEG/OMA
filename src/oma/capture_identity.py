"""Acquisition identities are independent of filenames, digests and trial order."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from string import hexdigits
from typing import Literal

from oma.meter_coverage import MeterInterval
from oma.pilot_drift import Medium

Role = Literal["meter", "forward_receiver", "reverse_receiver"]


@dataclass(frozen=True)
class CaptureIdentity:
    session: str
    run: str
    medium: Medium
    role: Role
    boundary: str
    clock: str
    epoch: str

    def __post_init__(self) -> None:
        for value in (self.session, self.run, self.boundary, self.clock, self.epoch):
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError("capture identifiers must be nonempty without edge whitespace")
        if self.medium not in ("copper", "fiber"):
            raise ValueError("invalid capture medium")
        if self.role not in ("meter", "forward_receiver", "reverse_receiver"):
            raise ValueError("invalid capture role")


@dataclass(frozen=True)
class CaptureWindow:
    """An independently established exact origin mapping, not a clock calibration."""

    identity: CaptureIdentity
    local: MeterInterval
    offset_to_trial_us: int

    def __post_init__(self) -> None:
        if type(self.offset_to_trial_us) is not int:
            raise ValueError("accepted origin offset must be integer microseconds")

    @property
    def mapped(self) -> MeterInterval:
        return MeterInterval(
            self.local.start_us + self.offset_to_trial_us,
            self.local.end_us + self.offset_to_trial_us,
        )


@dataclass(frozen=True)
class BoundCapture:
    """Capture-time association to the raw byte digest; not a signature."""

    window: CaptureWindow
    sha256_hex: str

    def __post_init__(self) -> None:
        value = self.sha256_hex
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(ch not in hexdigits.lower() for ch in value)
        ):
            raise ValueError("capture digest must be a lowercase SHA-256 hexadecimal string")

    @classmethod
    def from_bytes(cls, window: CaptureWindow, data: bytes) -> BoundCapture:
        return cls(window, sha256(data).hexdigest())

    def check(self, expected: CaptureWindow, raw: bytes) -> None:
        """Verify independent expected labels before trusting even a genuine raw digest."""
        if self.window != expected:
            raise ValueError("capture binding differs from the planned role, trial or clock")
        if self.sha256_hex != sha256(raw).hexdigest():
            raise ValueError("capture SHA-256 does not match the raw bytes")


@dataclass(frozen=True)
class TrialPlan:
    """Exactly one meter and two directional receivers for a fixed accepted window."""

    common: MeterInterval
    captures: tuple[CaptureWindow, ...]

    def __post_init__(self) -> None:
        if len(self.captures) != 3 or {c.identity.role for c in self.captures} != {
            "meter",
            "forward_receiver",
            "reverse_receiver",
        }:
            raise ValueError("trial needs exactly one of each capture role")
        if (
            len({(c.identity.session, c.identity.run, c.identity.medium) for c in self.captures})
            != 1
        ):
            raise ValueError("capture roles must belong to one session, run and medium")
        if any(c.mapped != self.common for c in self.captures):
            raise ValueError("capture window does not map to the accepted trial window")

    def for_role(self, role: Role) -> CaptureWindow:
        return next(capture for capture in self.captures if capture.identity.role == role)


@dataclass(frozen=True)
class CapturedInput:
    binding: BoundCapture
    raw: bytes


def verify_trial(plan: TrialPlan, supplied: tuple[CapturedInput, ...]) -> dict[Role, bytes]:
    """Return a complete verified role join; no input is inferred from list order."""
    result: dict[Role, bytes] = {}
    for item in supplied:
        role = item.binding.window.identity.role
        if role in result:
            raise ValueError(f"duplicate capture role: {role}")
        item.binding.check(plan.for_role(role), item.raw)
        result[role] = item.raw
    missing = {capture.identity.role for capture in plan.captures} - result.keys()
    if missing:
        raise ValueError("missing capture roles: " + ", ".join(sorted(missing)))
    return result


@dataclass(frozen=True)
class PairPlan:
    """A matched pair with distinct runs and matching measurement boundary definitions."""

    copper: TrialPlan
    optical: TrialPlan

    def __post_init__(self) -> None:
        cu = self.copper.for_role("meter").identity
        op = self.optical.for_role("meter").identity
        if (cu.medium, op.medium) != ("copper", "fiber"):
            raise ValueError("pair must be labeled copper then fiber")
        if cu.session != op.session or cu.run == op.run:
            raise ValueError("pair requires one session with distinct runs")
        for role in ("meter", "forward_receiver", "reverse_receiver"):
            a = self.copper.for_role(role).identity
            b = self.optical.for_role(role).identity
            if a.boundary != b.boundary:
                raise ValueError(f"pair measurement boundary differs: {role}")
