"""Conditional mean-power contrast retaining shared cumulative meter endpoints."""

from dataclasses import dataclass
from fractions import Fraction as F

from oma.meter_counter import CounterReading, counter_energy
from oma.meter_coverage import MeterInterval
from oma.pilot_drift import TimedWindow, block_timing


@dataclass(frozen=True)
class Endpoint:
    record_id: str
    reading: CounterReading

    def __post_init__(self) -> None:
        if not isinstance(self.record_id, str) or not self.record_id.strip():
            raise ValueError("Raw meter reading identity required")


@dataclass(frozen=True)
class CounterWindow:
    """Independently qualified, continuous interval of one cumulative counter."""

    window: TimedWindow
    before: Endpoint
    after: Endpoint
    scope: str
    continuous: bool

    def __post_init__(self) -> None:
        if not isinstance(self.scope, str) or not self.scope.strip():
            raise ValueError("Same electrical boundary and meter scope required")
        counter_energy(
            MeterInterval(self.window.start_us, self.window.end_us),
            self.before.reading,
            self.after.reading,
            continuous=self.continuous,
        )
        if self.before.record_id == self.after.record_id:
            raise ValueError("Distinct endpoint identities required")


def correlated_mean_power_difference_w(
    windows: tuple[CounterWindow, ...],
) -> tuple[F, F]:
    """Conservative fiber-minus-copper mean watts using identity-bound endpoints.

    All accepted windows must be disjoint, on one unreset meter counter
    channel/epoch and electrical scope. Identical raw endpoint IDs denote the
    same bounded cumulative quantity; an ID alias or conflicting values fail.
    This is a linear interval enclosure, not a statistical uncertainty model.
    It does not establish meter or service qualification.
    """
    timing = block_timing(tuple(w.window for w in windows), origin_us=0)
    if len({w.scope for w in windows}) != 1:
        raise ValueError("Mixed electrical scopes")
    readings: dict[str, CounterReading] = {}
    time_ids: dict[int, str] = {}
    weights: dict[str, F] = {}
    expected_epoch = (windows[0].before.reading.channel, windows[0].before.reading.epoch)
    for w in windows:
        direction = 1 if w.window.medium == "fiber" else -1
        count = timing.fiber_runs if direction == 1 else timing.copper_runs
        scale = F(direction, count * (w.window.end_us - w.window.start_us))
        for endpoint, weight in ((w.before, -scale), (w.after, scale)):
            r = endpoint.reading
            if (r.channel, r.epoch) != expected_epoch:
                raise ValueError("Mixed counter channel or epoch")
            if endpoint.record_id in readings and readings[endpoint.record_id] != r:
                raise ValueError("Conflicting repeated reading identity")
            if r.timestamp_us in time_ids and time_ids[r.timestamp_us] != endpoint.record_id:
                raise ValueError("Ambiguous timestamp identity")
            readings[endpoint.record_id] = r
            time_ids[r.timestamp_us] = endpoint.record_id
            weights[endpoint.record_id] = weights.get(endpoint.record_id, F(0)) + weight

    # An uninterrupted import-energy counter must admit a nondecreasing
    # sequence across all observed endpoints. Reject contradictions; monotonic
    # constraints can tighten, but never widen, the rectangular enclosure below.
    previous = 0
    for r in sorted(readings.values(), key=lambda x: x.timestamp_us):
        previous = max(previous, r.total_uj.lo)
        if previous > r.total_uj.hi:
            raise ValueError("No nondecreasing cumulative reading sequence")

    low = high = F(0)
    for key, factor in weights.items():
        bounds = readings[key].total_uj
        a, b = factor * bounds.lo, factor * bounds.hi
        low += min(a, b)
        high += max(a, b)
    return low, high
