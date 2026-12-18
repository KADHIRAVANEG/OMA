"""Offline receiver evidence for a fixed, predeclared UDP test sequence."""

from dataclasses import dataclass
from typing import Literal

from oma.paired_link import IntegerBounds


@dataclass(frozen=True)
class SequenceSpan:
    """Half-open unwrapped sequence numbers; one accepted stream and window."""

    start: int
    end: int

    def __post_init__(self) -> None:
        if (
            type(self.start) is not int
            or type(self.end) is not int
            or not 0 <= self.start < self.end
        ):
            raise ValueError("sequence range must have ordered nonnegative integer endpoints")

    @property
    def count(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class ReceiverPlan:
    expected: SequenceSpan
    useful_octets_per_packet: int

    def __post_init__(self) -> None:
        size = self.useful_octets_per_packet
        if type(size) is not int or size <= 0:
            raise ValueError("useful payload size must be a positive integer")

    @property
    def useful_bits_per_packet(self) -> int:
        return 8 * self.useful_octets_per_packet


@dataclass(frozen=True)
class Receipt:
    """One receiver record in arrival order, after offline stream filtering."""

    seq: int
    useful_octets: int
    integrity_ok: bool

    def __post_init__(self) -> None:
        if type(self.seq) is not int or self.seq < 0:
            raise ValueError("receipt sequence must be a nonnegative integer")
        if type(self.useful_octets) is not int or self.useful_octets < 0:
            raise ValueError("receipt useful octets must be a nonnegative integer")
        if type(self.integrity_ok) is not bool:
            raise ValueError("receipt integrity must be explicitly boolean")


def missing_spans(expected: SequenceSpan, verified: set[int]) -> tuple[SequenceSpan, ...]:
    """Find edge and interior gaps without allocating every expected sequence number."""
    gaps = []
    cursor = expected.start
    for sequence in sorted(verified):
        if type(sequence) is not int or not expected.start <= sequence < expected.end:
            raise ValueError("verified sequence outside expected range")
        if sequence > cursor:
            gaps.append(SequenceSpan(cursor, sequence))
        cursor = sequence + 1
    if cursor < expected.end:
        gaps.append(SequenceSpan(cursor, expected.end))
    return tuple(gaps)


@dataclass(frozen=True)
class DeliveryEvidence:
    useful_bits: IntegerBounds
    missing_packets: IntegerBounds
    unverified_spans: tuple[SequenceSpan, ...]
    duplicate_receipts: int
    capture_complete: bool
    outside_range: int
    invalid_integrity: int
    wrong_size: int
    first_observations_below_high_water: int


def assess_delivery(
    plan: ReceiverPlan, receipts: tuple[Receipt, ...], *, capture_complete: bool
) -> DeliveryEvidence:
    """Only count unique verified records; incomplete capture yields bounds, not proven loss."""
    if type(capture_complete) is not bool:
        raise ValueError("capture completeness must be explicitly boolean")
    verified: set[int] = set()
    duplicates = 0
    outside = bad = size = reordered = 0
    highest = plan.expected.start - 1
    for receipt in receipts:
        if not plan.expected.start <= receipt.seq < plan.expected.end:
            outside += 1
            continue
        if not receipt.integrity_ok:
            bad += 1
            continue
        if receipt.useful_octets != plan.useful_octets_per_packet:
            size += 1
            continue
        if receipt.seq in verified:
            duplicates += 1
            continue
        if receipt.seq < highest:
            reordered += 1
        highest = max(highest, receipt.seq)
        verified.add(receipt.seq)
    known = len(verified)
    expected = plan.expected.count
    uncertain = 0 if capture_complete else expected - known
    bits = plan.useful_bits_per_packet
    return DeliveryEvidence(
        IntegerBounds(known * bits, (known + uncertain) * bits),
        IntegerBounds(expected - known - uncertain, expected - known),
        missing_spans(plan.expected, verified),
        duplicates,
        capture_complete,
        outside,
        bad,
        size,
        reordered,
    )


@dataclass(frozen=True)
class ServiceCheck:
    outcome: Literal["pass", "fail", "unresolved"]
    longest_missing_run: IntegerBounds


def qualify_delivery(
    evidence: DeliveryEvidence, *, max_missing: int, max_missing_run: int
) -> ServiceCheck:
    """Predeclared count and continuity requirements, with no timing or wire-BER claim."""
    for value in (max_missing, max_missing_run):
        if type(value) is not int or value < 0:
            raise ValueError("missing limits must be nonnegative integers")
    longest = max((span.count for span in evidence.unverified_spans), default=0)
    run = IntegerBounds(longest if evidence.capture_complete else 0, longest)
    if evidence.missing_packets.lo > max_missing or run.lo > max_missing_run:
        return ServiceCheck("fail", run)
    if evidence.missing_packets.hi <= max_missing and run.hi <= max_missing_run:
        return ServiceCheck("pass", run)
    return ServiceCheck("unresolved", run)


def verify_sender_ranges(plan: ReceiverPlan, emitted: tuple[SequenceSpan, ...]) -> None:
    """Check the declared sender export covers the expected range exactly once."""
    cursor = plan.expected.start
    for span in emitted:
        if span.start != cursor or span.end > plan.expected.end:
            raise ValueError("sender ranges are gapped, overlapping or outside the trial")
        cursor = span.end
    if cursor != plan.expected.end:
        raise ValueError("sender ranges do not cover the full expected trial")
