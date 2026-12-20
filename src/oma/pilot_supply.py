"""Offline AC supply evidence for one matched Gigabit pilot block."""

from dataclasses import dataclass

from oma.meter_aperture import Bounds


@dataclass(frozen=True)
class SupplyPlane:
    """Declared source, meter input, time epoch, and acquisition mode."""

    source: str
    input_id: str
    epoch: str
    mode: str

    def __post_init__(self) -> None:
        if any(not field.strip() for field in (self.source, self.input_id, self.epoch, self.mode)):
            raise ValueError("missing supply-plane identity")


@dataclass(frozen=True)
class Leg:
    """One accepted power window and its supply summary on the same support."""

    capture: str
    plane: SupplyPlane
    power_window_us: Bounds
    power_uw: Bounds
    supply_window_us: Bounds | None
    supply_evidence: str | None
    mean_rms_mv: Bounds | None
    mean_freq_mhz: Bounds | None

    def __post_init__(self) -> None:
        span = self.power_window_us
        if not self.capture.strip() or span.lower < 0 or span.lower == span.upper:
            raise ValueError("invalid capture identity or power window")
        if self.power_uw.lower < 0:
            raise ValueError("total active power cannot be negative")
        if self.supply_evidence is not None and not self.supply_evidence.strip():
            raise ValueError("empty supply evidence identity")
        if self.supply_window_us is not None:
            supply = self.supply_window_us
            if supply.lower < 0 or supply.lower == supply.upper:
                raise ValueError("invalid supply window")
        for reading in (self.mean_rms_mv, self.mean_freq_mhz):
            if reading is not None and reading.lower <= 0:
                raise ValueError("AC summary bounds must be positive")

    @property
    def coextensive(self) -> bool:
        """No whole-window inference from a narrower or unattested supply record."""
        return self.supply_evidence is not None and self.supply_window_us == self.power_window_us
