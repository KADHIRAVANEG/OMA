"""Acquisition identities are independent of filenames, digests and trial order."""

from dataclasses import dataclass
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
