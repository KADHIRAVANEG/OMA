"""Draft a fixed counterbalanced run sheet before collecting any pilot evidence."""

from dataclasses import dataclass
from fractions import Fraction

from oma.pilot_drift import Medium, TimedWindow, block_timing, counterbalanced_timing


@dataclass(frozen=True)
class RunPlan:
    """Times are elapsed microseconds from a future, separately witnessed start."""

    run_prefix: str
    pairs: int
    first: Medium
    window_us: int
    setup_us: int
    copper_to_fiber_us: int
    fiber_to_copper_us: int
    same_medium_gap_us: int
    between_blocks_us: int
    session_limit_us: int

    def __post_init__(self) -> None:
        if (
            not self.run_prefix
            or not self.run_prefix[0].isalnum()
            or any(not (x.isascii() and (x.isalnum() or x in "-_")) for x in self.run_prefix)
        ):
            raise ValueError(
                "run prefix must start alphanumeric and use ASCII letters, numbers, - or _"
            )
        if self.first not in ("copper", "fiber"):
            raise ValueError("first medium must be copper or fiber")
        if type(self.pairs) is not int or not 1 <= self.pairs <= 100:
            raise ValueError("pairs must be between 1 and 100")
        for value in (
            self.window_us,
            self.setup_us,
            self.copper_to_fiber_us,
            self.fiber_to_copper_us,
            self.same_medium_gap_us,
            self.between_blocks_us,
            self.session_limit_us,
        ):
            if type(value) is not int or value <= 0:
                raise ValueError("window, setup, gaps and session limit require positive integers")

        if self.between_blocks_us < self.switch_gap_us:
            raise ValueError("between-block pause must allow a medium change")

    @property
    def switch_gap_us(self) -> int:
        """Use the slower planned swap on both sides; the faster side waits unloaded."""
        return max(self.copper_to_fiber_us, self.fiber_to_copper_us)

    @property
    def required_us(self) -> int:
        blocks = 2 * self.pairs
        block_us = 4 * self.window_us + 2 * self.switch_gap_us + self.same_medium_gap_us
        return self.setup_us + blocks * block_us + (blocks - 1) * self.between_blocks_us


@dataclass(frozen=True)
class PlannedRun:
    half_id: str
    slot: int
    medium: Medium
    run_id: str
    planned_start_us: int
    planned_end_us: int


def draft(plan: RunPlan) -> tuple[PlannedRun, ...]:
    """Emit both orientations or refuse the entire pair roster if time is too short."""
    if plan.required_us > plan.session_limit_us:
        raise ValueError(f"complete planned roster needs {plan.required_us} microseconds")
    rows = []
    start = plan.setup_us
    second: Medium = "fiber" if plan.first == "copper" else "copper"
    patterns = ((plan.first, second, second, plan.first), (second, plan.first, plan.first, second))
    for index in range(2 * plan.pairs):
        half_id = f"{plan.run_prefix}-b{index + 1:03d}"
        for step, medium in enumerate(patterns[index % 2], start=1):
            end = start + plan.window_us
            rows.append(PlannedRun(half_id, step, medium, f"{half_id}-s{step}", start, end))
            gap = {
                1: plan.switch_gap_us,
                2: plan.same_medium_gap_us,
                3: plan.switch_gap_us,
                4: plan.between_blocks_us,
            }[step]
            start = end + gap
    return tuple(rows)


def planned_moments(rows: tuple[PlannedRun, ...]) -> tuple[tuple[str, Fraction, Fraction], ...]:
    """Expose drift diagnostics for the drafted offsets, never the realized trial."""
    if not rows or len(rows) % 8:
        raise ValueError("expected complete drafted eight-run pairs")
    for pair_start in range(0, len(rows), 8):
        pair = rows[pair_start : pair_start + 8]
        counterbalanced_timing(_windows(pair), origin_us=0, first=pair[0].medium)
    results = []
    for start in range(0, len(rows), 4):
        block = rows[start : start + 4]
        if any(row.half_id != block[0].half_id for row in block):
            raise ValueError("mixed block labels")
        timing = block_timing(_windows(block), origin_us=0)
        results.append((block[0].half_id, timing.delta_minutes, timing.delta_minutes_squared))
    return tuple(results)


def _windows(rows: tuple[PlannedRun, ...]) -> tuple[TimedWindow, ...]:
    return tuple(
        TimedWindow(row.run_id, row.medium, row.planned_start_us, row.planned_end_us)
        for row in rows
    )
