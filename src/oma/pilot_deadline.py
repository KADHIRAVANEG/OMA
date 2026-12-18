"""Optional bounded one-way deadline analysis of retained packet observations."""

from dataclasses import dataclass
from typing import Literal

from oma.receiver_evidence import SequenceSpan


def _uint(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} requires a nonnegative integer")


@dataclass(frozen=True)
class TimeBounds:
    """Closed timestamp bounds in integer microseconds on a declared reference."""

    lo: int
    hi: int

    def __post_init__(self) -> None:
        if type(self.lo) is not int or type(self.hi) is not int or self.lo > self.hi:
            raise ValueError("time bounds must be ordered integer microseconds")


SeenState = Literal["timely", "late", "deadline_uncertain", "inconsistent"]


@dataclass(frozen=True)
class SeenDelay:
    state: SeenState
    signed_us: TimeBounds


def seen_delay(tx: TimeBounds, rx: TimeBounds, *, deadline_us: int) -> SeenDelay:
    """Use the full uncertainty rectangle and an inclusive maximum delay."""
    _uint(deadline_us, "deadline_us")
    delta = TimeBounds(rx.lo - tx.hi, rx.hi - tx.lo)
    if delta.hi < 0:
        return SeenDelay("inconsistent", delta)
    if delta.hi <= deadline_us:
        return SeenDelay("timely", delta)
    if delta.lo > deadline_us:
        return SeenDelay("late", delta)
    return SeenDelay("deadline_uncertain", delta)


def absence_establishes_miss(
    tx: TimeBounds,
    observed: TimeBounds | None,
    *,
    deadline_us: int,
    guard_us: int,
) -> bool:
    """Absence needs continuous capture through the latest possible deadline and guard."""
    _uint(deadline_us, "deadline_us")
    _uint(guard_us, "guard_us")
    if observed is None:
        return False
    return observed.lo <= tx.lo and observed.hi >= tx.hi + deadline_us + guard_us


def _label(value: str) -> None:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("expected a nonempty canonical label")


Plane = Literal["host", "wire"]


@dataclass(frozen=True)
class Basis:
    reference_id: str
    plane: Plane
    calibration_id: str | None

    def __post_init__(self) -> None:
        _label(self.reference_id)
        if self.plane not in ("host", "wire"):
            raise ValueError("timestamp plane must be host or wire")
        if self.calibration_id is not None:
            _label(self.calibration_id)


@dataclass(frozen=True)
class Stamp:
    time_us: TimeBounds
    basis: Basis


def basis_issue(basis: Basis, *, reference_id: str, plane: Plane) -> str | None:
    """Shared timestamp units do not prove synchronization or a common plane."""
    if basis.reference_id != reference_id:
        return "inconsistent_reference"
    if basis.plane != plane:
        return "inconsistent_plane"
    if basis.calibration_id is None:
        return "missing_calibration"
    return None


Direction = Literal["a_to_b", "b_to_a"]


@dataclass(frozen=True)
class StreamKey:
    run_id: str
    stream_id: str
    direction: Direction

    def __post_init__(self) -> None:
        _label(self.run_id)
        _label(self.stream_id)
        if self.direction not in ("a_to_b", "b_to_a"):
            raise ValueError("expected a_to_b or b_to_a direction")


@dataclass(frozen=True)
class PacketStamp:
    sequence: int
    stamp: Stamp

    def __post_init__(self) -> None:
        _uint(self.sequence, "sequence")


def join_population(
    expected: SequenceSpan,
    tx: tuple[PacketStamp, ...],
    rx: tuple[PacketStamp, ...],
) -> tuple[tuple[int, Stamp, Stamp | None], ...]:
    """The complete planned sender roster, not the amount received, is the population."""
    sides = []
    for side, records in (("sender", tx), ("receiver", rx)):
        lookup: dict[int, Stamp] = {}
        for record in records:
            seq = record.sequence
            if not expected.start <= seq < expected.end:
                raise ValueError(f"{side} sequence outside declared population")
            if seq in lookup:
                raise ValueError(
                    f"duplicate {side} sequence; retain one witnessed first valid receipt"
                )
            lookup[seq] = record.stamp
        sides.append(lookup)
    sent, received = sides
    if len(sent) != expected.count:
        raise ValueError("sender roster incomplete; the deadline denominator is not established")
    return tuple((seq, sent[seq], received.get(seq)) for seq in sorted(sent))


@dataclass(frozen=True)
class DeadlinePlan:
    stream: StreamKey
    expected: SequenceSpan
    reference_id: str
    plane: Plane
    deadline_us: int
    guard_us: int
    max_misses: int

    def __post_init__(self) -> None:
        _label(self.reference_id)
        if self.plane not in ("host", "wire"):
            raise ValueError("timestamp plane must be host or wire")
        _uint(self.deadline_us, "deadline_us")
        _uint(self.guard_us, "guard_us")
        _uint(self.max_misses, "max_misses")
        if self.max_misses > self.expected.count:
            raise ValueError("miss budget cannot exceed sender population")


PacketState = Literal[
    "timely",
    "late",
    "deadline_uncertain",
    "late_receipt_unresolved",
    "inconsistent",
    "uncalibrated",
    "absent_with_coverage",
    "absent_unresolved",
]


@dataclass(frozen=True)
class PacketDeadline:
    sequence: int
    state: PacketState
    reason: str
    delay_us: TimeBounds | None = None


def assess_packet(
    seq: int, tx: Stamp, rx: Stamp | None, coverage: Stamp | None, plan: DeadlinePlan
) -> PacketDeadline:
    """Coverage time is a guaranteed complete interval, not uncertain endpoints."""
    for label, evidence in (
        ("sender", tx),
        ("receiver" if rx is not None else "receiver_coverage", rx or coverage),
    ):
        if evidence is not None:
            issue = basis_issue(evidence.basis, reference_id=plan.reference_id, plane=plan.plane)
            if issue is not None:
                state: PacketState = (
                    "uncalibrated" if issue == "missing_calibration" else "inconsistent"
                )
                return PacketDeadline(seq, state, f"{label}_{issue}")
    if rx is not None:
        seen = seen_delay(tx.time_us, rx.time_us, deadline_us=plan.deadline_us)
        reason = "negative_delay_inconsistent" if seen.state == "inconsistent" else "delay_envelope"
        if seen.state == "late":
            # The retained receipt may be a later copy. Exclude an unseen timely
            # copy only when its entire arrival opportunity was covered.
            issue = (
                basis_issue(coverage.basis, reference_id=plan.reference_id, plane=plan.plane)
                if coverage is not None
                else "coverage_missing"
            )
            if issue is not None or not absence_establishes_miss(
                tx.time_us,
                coverage.time_us if coverage is not None else None,
                deadline_us=plan.deadline_us,
                guard_us=plan.guard_us,
            ):
                return PacketDeadline(
                    seq,
                    "late_receipt_unresolved",
                    issue or "earlier_receipt_not_excluded",
                    seen.signed_us,
                )
        return PacketDeadline(seq, seen.state, reason, seen.signed_us)
    if absence_establishes_miss(
        tx.time_us,
        coverage.time_us if coverage is not None else None,
        deadline_us=plan.deadline_us,
        guard_us=plan.guard_us,
    ):
        return PacketDeadline(seq, "absent_with_coverage", "complete_receiver_horizon")
    return PacketDeadline(seq, "absent_unresolved", "receiver_horizon_not_established")


Verdict = Literal["pass", "fail", "unresolved", "invalid_evidence"]


@dataclass(frozen=True)
class DeadlineReport:
    verdict: Verdict
    definite_misses: int
    possible_misses: int
    timely: int
    intended_packets: int
    packets: tuple[PacketDeadline, ...]


def qualify_deadline(
    plan: DeadlinePlan,
    *,
    stream: StreamKey,
    tx: tuple[PacketStamp, ...],
    rx: tuple[PacketStamp, ...],
    coverage: Stamp | None,
) -> DeadlineReport:
    """Deterministic bounds for this finite population, not a reliability estimate."""
    if stream != plan.stream:
        raise ValueError("observation stream identity does not match the declared deadline plan")
    rows = tuple(
        assess_packet(seq, sent, received, coverage, plan)
        for seq, sent, received in join_population(plan.expected, tx, rx)
    )
    lo = sum(r.state in ("late", "absent_with_coverage") for r in rows)
    timely = sum(r.state == "timely" for r in rows)
    hi = len(rows) - timely
    verdict: Verdict = "unresolved"
    if any(r.state == "inconsistent" for r in rows):
        verdict = "invalid_evidence"
    elif hi <= plan.max_misses:
        verdict = "pass"
    elif lo > plan.max_misses:
        verdict = "fail"
    return DeadlineReport(verdict, lo, hi, timely, len(rows), rows)
