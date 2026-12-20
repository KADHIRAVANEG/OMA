"""Offline qualification of two-ended linked idle, not wire silence or EEE telemetry."""

from dataclasses import dataclass


@dataclass(frozen=True)
class IdleWindow:
    """The accepted half-open power window, with a declared path and time basis."""

    capture: str
    epoch: str
    profile: str
    endpoints: tuple[str, str]
    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        if len(self.endpoints) != 2 or len(set(self.endpoints)) != 2:
            raise ValueError("expected two distinct path endpoint IDs")
        if any(not s.strip() for s in (self.capture, self.epoch, self.profile, *self.endpoints)):
            raise ValueError("missing path identity")
        if (
            type(self.start_us) is not int
            or type(self.end_us) is not int
            or not 0 <= self.start_us < self.end_us
        ):
            raise ValueError("accepted idle window must be positive and half-open")
