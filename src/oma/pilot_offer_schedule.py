"""Audit attempted-offer timing against a frozen application schedule."""

import json
from dataclasses import asdict, dataclass

from oma.pilot_deadline import TimeBounds
from oma.receiver_evidence import SequenceSpan


@dataclass(frozen=True)
class OfferSchedule:
    start_us: int
    end_us: int
    period_us: int
    tolerance_us: int
    first_sequence: int = 0

    def __post_init__(self) -> None:
        values = (
            self.start_us,
            self.end_us,
            self.period_us,
            self.tolerance_us,
            self.first_sequence,
        )
        if any(type(n) is not int for n in values):
            raise ValueError("schedule fields must be integers")
        if (
            not 0 <= self.start_us < self.end_us
            or self.period_us <= 0
            or not 0 <= self.tolerance_us < self.period_us
            or self.first_sequence < 0
            or self.roster.end > 2**64
        ):
            raise ValueError("invalid fixed offer schedule or tolerance")

    @property
    def roster(self) -> SequenceSpan:
        count = (self.end_us - self.start_us + self.period_us - 1) // self.period_us
        return SequenceSpan(self.first_sequence, self.first_sequence + count)

    def due(self, sequence: int) -> int:
        if type(sequence) is not int or not self.roster.start <= sequence < self.roster.end:
            raise ValueError("attempt sequence outside frozen schedule")
        return self.start_us + (sequence - self.first_sequence) * self.period_us


@dataclass(frozen=True)
class AttemptTime:
    sequence: int
    time: TimeBounds


@dataclass(frozen=True)
class ScheduleAudit:
    planned: int
    observed_attempts: int
    on_time: int
    outside_tolerance: int
    unresolved_time: int
    missing_witnesses: int
    definitely_attempted_in_window: int
    possibly_attempted_in_window: int
    collection_complete: bool
    schedule_demonstrated: bool


def audit(
    plan: OfferSchedule, attempts: tuple[AttemptTime, ...], *, collection_complete: bool
) -> ScheduleAudit:
    """Audit application attempt times, not send results, wire timing or delivery."""
    if type(collection_complete) is not bool:
        raise ValueError("collection completeness must be explicit")
    seen = set()
    on_time = outside = unresolved = definite = possible = 0
    for entry in attempts:
        if not isinstance(entry.time, TimeBounds):
            raise ValueError("attempt requires bounded timestamps")
        due = plan.due(entry.sequence)
        if entry.sequence in seen:
            raise ValueError("duplicate attempt sequence")
        seen.add(entry.sequence)
        last = min(due + plan.tolerance_us, plan.end_us - 1)
        lo, hi = entry.time.lo, entry.time.hi
        if due <= lo and hi <= last:
            on_time += 1
        elif hi < due or lo > last:
            outside += 1
        else:
            unresolved += 1
        if plan.start_us <= lo and hi < plan.end_us:
            definite += 1
        if hi >= plan.start_us and lo < plan.end_us:
            possible += 1
    missing = plan.roster.count - len(seen)
    return ScheduleAudit(
        plan.roster.count,
        len(seen),
        on_time,
        outside,
        unresolved,
        missing,
        definite,
        possible,
        collection_complete,
        collection_complete and on_time == plan.roster.count,
    )


def synthetic_stall() -> dict[str, object]:
    """Invented comparator: no actual network, writer or queue was exercised."""
    plan = OfferSchedule(0, 100_000, 100, 0)
    pause_start, pause_end = 40_000, 44_000
    capacity = 16
    scheduled = [(seq, plan.due(seq)) for seq in range(plan.roster.start, plan.roster.end)]

    def times(mode: str) -> tuple[AttemptTime, ...]:
        attempts = []
        for seq, due in scheduled:
            tick = due
            if mode == "coupled" and due >= pause_start:
                tick += pause_end - pause_start
            if mode == "catch_up" and pause_start <= due < pause_end:
                tick = pause_end
            attempts.append(AttemptTime(seq, TimeBounds(tick, tick)))
        return tuple(attempts)

    arrivals = sum(pause_start <= due < pause_end for _, due in scheduled)
    return {
        "classification": "synthetic_stall_only",
        "plan": asdict(plan),
        "pause_us": [pause_start, pause_end],
        "coupled": asdict(audit(plan, times("coupled"), collection_complete=True)),
        "catch_up": asdict(audit(plan, times("catch_up"), collection_complete=True)),
        "independent": asdict(audit(plan, times("independent"), collection_complete=True)),
        "independent_pause_arrivals": arrivals,
        "illustrative_empty_queue_capacity": capacity,
        "illustrative_queue_pending": min(arrivals, capacity),
        "illustrative_queue_refused": max(0, arrivals - capacity),
        "service_qualified": False,
    }


if __name__ == "__main__":
    print(json.dumps(synthetic_stall(), sort_keys=True, indent=2))
