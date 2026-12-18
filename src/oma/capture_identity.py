"""Acquisition identities are independent of filenames, digests and trial order."""

from dataclasses import dataclass
from typing import Literal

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
