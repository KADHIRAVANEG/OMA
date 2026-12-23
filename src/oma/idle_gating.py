"""Offline break-even screen for a hypothetical link low-power state."""

from dataclasses import dataclass
from typing import Literal

from oma.paired_link import IntegerBounds

# mW × microseconds = nJ. No hardware parameters or service claims are implied.


@dataclass(frozen=True)
class SleepBudget:
    """Bounds relative to an unchanged, ready-idle link.

    Reserve includes entry/wake time not earning a sleep saving. Transition
    cost is incremental against remaining ready over the same reserved time.
    Its energy must not also be included in the steady-state power reduction.
    """

    ready_minus_sleep_mw: IntegerBounds
    reserve_us: IntegerBounds
    transition_nj: IntegerBounds


@dataclass(frozen=True)
class Opportunity:
    gap_us: int
    net_saving_nj: tuple[int, int] | None
    status: Literal["reserve_unqualified", "saving", "no_positive_saving", "unresolved"]


def evaluate_gap(gap_us: int, budget: SleepBudget) -> Opportunity:
    """Conditional on a truly idle gap and restored service by its end."""
    if type(gap_us) is not int or gap_us <= 0:
        raise ValueError("idle gap must be a positive integer number of microseconds")
    if gap_us < budget.reserve_us.hi:
        return Opportunity(gap_us, None, "reserve_unqualified")
    lower = (
        gap_us - budget.reserve_us.hi
    ) * budget.ready_minus_sleep_mw.lo - budget.transition_nj.hi
    upper = (
        gap_us - budget.reserve_us.lo
    ) * budget.ready_minus_sleep_mw.hi - budget.transition_nj.lo
    status: Literal["saving", "no_positive_saving", "unresolved"] = "unresolved"
    if lower > 0:
        status = "saving"
    elif upper <= 0:
        status = "no_positive_saving"
    return Opportunity(gap_us, (lower, upper), status)


@dataclass(frozen=True)
class IdleTraceScreen:
    window_us: int
    active_us: int
    gaps: tuple[Opportunity, ...]
    selected_count: int
    selected_saving_nj: tuple[int, int]


def screen_trace(
    active_us: int, idle_gaps_us: tuple[int, ...], budget: SleepBudget
) -> IdleTraceScreen:
    """Evaluate pre-separated idle gaps; choose only strictly positive lower bounds.

    This is an offline oracle with known future gap lengths. It assumes
    nonoverlapping eligible gaps, an independently valid service schedule,
    repeated identical state costs, and no interactions between transitions.
    It is not an online power controller or proof of achievable savings.
    """
    if type(active_us) is not int or active_us <= 0:
        raise ValueError("active duration must be positive integer microseconds")
    gaps = tuple(evaluate_gap(gap, budget) for gap in idle_gaps_us)
    chosen = tuple(
        gap.net_saving_nj
        for gap in gaps
        if gap.status == "saving" and gap.net_saving_nj is not None
    )
    return IdleTraceScreen(
        active_us + sum(gap.gap_us for gap in gaps),
        active_us,
        gaps,
        len(chosen),
        (sum(x[0] for x in chosen), sum(x[1] for x in chosen)),
    )
