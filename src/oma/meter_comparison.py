"""Pass explicitly covered meter bins to the existing pilot service gate."""

from dataclasses import dataclass

from oma.meter_coverage import EnergyBin, MeterInterval, assess_coverage, total_energy
from oma.paired_link import IntegerBounds, Observation, PairedDecision, compare, qualification


@dataclass(frozen=True)
class MeteredLeg:
    """One accepted traffic window and its independently aligned meter input."""

    observation: Observation
    window: MeterInterval
    bins: tuple[EnergyBin, ...]
    missing_power_uw: IntegerBounds | None = None

    def __post_init__(self) -> None:
        if self.window.duration_us != self.observation.elapsed_us:
            raise ValueError("nominal traffic duration must match the supplied window")


def compare_metered(
    copper: MeteredLeg, optical: MeteredLeg, *, minimum_bps: int, tolerance_ppm: int
) -> PairedDecision:
    """Withhold ratios if either energy total is unknown; do not bypass service screening."""
    energy = tuple(
        total_energy(assess_coverage(leg.window, leg.bins), missing_power_uw=leg.missing_power_uw)
        for leg in (copper, optical)
    )
    settings = {"minimum_bps": minimum_bps, "tolerance_ppm": tolerance_ppm}
    if energy[0] is None or energy[1] is None:
        missing = tuple(
            f"{medium}_meter_energy_unbounded"
            for medium, total in zip(("copper", "optical"), energy, strict=True)
            if total is None
        )
        return PairedDecision(
            "not_comparable",
            qualification(copper.observation, optical.observation, **settings) + missing,
        )
    return compare(
        copper.observation,
        optical.observation,
        copper_energy_uj=energy[0],
        optical_energy_uj=energy[1],
        **settings,
    )
