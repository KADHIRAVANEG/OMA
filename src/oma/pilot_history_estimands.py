"""Exact conditional history contrasts for qualified event-conditioned windows.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from dataclasses import dataclass
from fractions import Fraction as F
from typing import Literal

from oma.pilot_drift import Medium, TimedWindow, block_timing
from oma.pilot_energy_drift import ExactServiceWindow
from oma.pilot_history import (
    LinkEvent,
    ObservedSpan,
    coverage_issues,
    settling_issues,
    trace_history,
)


@dataclass(frozen=True)
class ExactEnergyWindow:
    service: ExactServiceWindow
    integrated_energy_uj: int

    def __post_init__(self) -> None:
        if type(self.integrated_energy_uj) is not int or self.integrated_energy_uj <= 0:
            raise ValueError("Exact positive loaded energy required")

    @property
    def window(self) -> TimedWindow:
        return self.service.window

    @property
    def pj_per_bit(self) -> F:
        return F(self.integrated_energy_uj * 1_000_000, self.service.delivered_bits)


@dataclass(frozen=True)
class HistoryContrast:
    """Equal window mean energy per useful bit, fiber minus copper."""

    copper_pj_per_bit: F
    fiber_pj_per_bit: F
    savings_fraction: F
    delta_power_minutes: F
    delta_power_minutes_squared: F
    energy_drift_factors: tuple[F, F, F]


def _contrast(rows: tuple[ExactEnergyWindow, ...], *, origin_us: int) -> HistoryContrast:
    copper = tuple(r for r in rows if r.window.medium == "copper")
    fiber = tuple(r for r in rows if r.window.medium == "fiber")

    def mean(group: tuple[ExactEnergyWindow, ...]) -> F:
        return sum((r.pj_per_bit for r in group), start=F(0)) / len(group)

    def coefficients(group: tuple[ExactEnergyWindow, ...]) -> tuple[F, F, F]:
        values = [r.service.factors(origin_us=origin_us) for r in group]

        def at(i: Literal[0, 1, 2]) -> F:
            return sum((row[i] for row in values), start=F(0)) / len(group)

        return at(0), at(1), at(2)

    c, f = mean(copper), mean(fiber)
    c_drift, f_drift = coefficients(copper), coefficients(fiber)
    timing = block_timing(tuple(r.window for r in rows), origin_us=origin_us)
    return HistoryContrast(
        c,
        f,
        1 - f / c,
        timing.delta_minutes,
        timing.delta_minutes_squared,
        (f_drift[0] - c_drift[0], f_drift[1] - c_drift[1], f_drift[2] - c_drift[2]),
    )


def conditioned_contrasts(
    observations: tuple[ExactEnergyWindow, ...],
    events: tuple[LinkEvent, ...],
    *,
    initial: Medium,
    span: ObservedSpan,
    settling_min_us: int,
    origin_us: int,
) -> dict[str, HistoryContrast]:
    """Narrow equal-mixture diagnostic of explicitly event-conditioned windows.

    Every accepted window must follow exactly one newly completed known reset
    or switch. Held windows, intervening changes, unknown and disrupted history
    cannot be silently recoded from the accepted roster. All four edge counts
    must be equal and nonzero. Inputs are exact synthetic or independently
    qualified observations; a declaration does not verify physical coverage.
    """
    windows = tuple(r.window for r in observations)
    history = trace_history(windows, events, initial=initial)
    if coverage_issues(windows, events, span) or settling_issues(
        history, copper_min_us=settling_min_us, fiber_min_us=settling_min_us
    ):
        raise ValueError("Known coverage and settling required")
    groups: dict[Medium, list[ExactEnergyWindow]] = {"copper": [], "fiber": []}
    edges: dict[tuple[Medium, Medium], int] = {
        ("copper", "copper"): 0,
        ("copper", "fiber"): 0,
        ("fiber", "copper"): 0,
        ("fiber", "fiber"): 0,
    }
    for row, h in zip(observations, history, strict=True):
        if (
            h.exposure not in ("reset", "switched")
            or h.event_predecessor is None
            or len(h.completed_event_ids) != 1
            or h.overlapping_event_ids
        ):
            raise ValueError("Exactly one new witnessed reset or switch required per window")
        groups[h.event_predecessor].append(row)
        edges[(h.event_predecessor, h.medium)] += 1
    if len(set(edges.values())) != 1 or min(edges.values()) == 0:
        raise ValueError("All four witnessed edge counts must be equal and nonzero")
    return {
        "equal_history_mixture": _contrast(observations, origin_us=origin_us),
        "after_copper": _contrast(tuple(groups["copper"]), origin_us=origin_us),
        "after_fiber": _contrast(tuple(groups["fiber"]), origin_us=origin_us),
    }
