"""Audit application send results against an independently frozen pilot roster."""

from dataclasses import dataclass
from typing import Literal

from oma.pilot_frame import FRAME_OVERHEAD, MAX_USEFUL_OCTETS
from oma.receiver_evidence import SequenceSpan, missing_spans


@dataclass(frozen=True)
class SendAttempt:
    sequence: int
    submitted_octets: int
    outcome: Literal["returned", "error", "unknown"]
    returned_octets: int | None

    def __post_init__(self) -> None:
        if type(self.sequence) is not int or not 0 <= self.sequence < 2**64:
            raise ValueError("attempt sequence must be an unsigned 64-bit integer")
        if type(self.submitted_octets) is not int or self.submitted_octets < 0:
            raise ValueError("attempt requires submitted octets")
        if self.outcome == "returned":
            if type(self.returned_octets) is not int or self.returned_octets < 0:
                raise ValueError("a return requires a nonnegative octet count")
        elif self.outcome not in ("error", "unknown") or self.returned_octets is not None:
            raise ValueError("send error or unknown result must not contain returned octets")


@dataclass(frozen=True)
class SenderOfferAudit:
    accepted_at_application: int
    wrong_datagram_size: tuple[int, ...]
    send_errors: tuple[int, ...]
    unknown_results: tuple[int, ...]
    unobserved: tuple[SequenceSpan, ...]
    usable_sender_ranges: tuple[SequenceSpan, ...]


def audit_sender_offer(
    expected: SequenceSpan, useful_octets: int, attempts: tuple[SendAttempt, ...]
) -> SenderOfferAudit:
    """Never silently shrink the expected roster when send evidence is incomplete."""
    if type(useful_octets) is not int or not 1 <= useful_octets <= MAX_USEFUL_OCTETS:
        raise ValueError("useful octets outside framed pilot bounds")
    if expected.end > 2**64:
        raise ValueError("offer roster exceeds the nonwrapping 64-bit sequence space")
    seen: set[int] = set()
    accepted = 0
    wrong_size: list[int] = []
    errors: list[int] = []
    unknown: list[int] = []
    for attempt in attempts:
        seq = attempt.sequence
        if seq in seen or not expected.start <= seq < expected.end:
            raise ValueError("duplicate or out-of-roster send attempt")
        seen.add(seq)
        if attempt.outcome == "unknown":
            unknown.append(seq)
        elif attempt.outcome == "error":
            errors.append(seq)
        elif attempt.returned_octets == attempt.submitted_octets == useful_octets + FRAME_OVERHEAD:
            accepted += 1
        else:
            wrong_size.append(seq)
    return SenderOfferAudit(
        accepted,
        tuple(sorted(wrong_size)),
        tuple(sorted(errors)),
        tuple(sorted(unknown)),
        missing_spans(expected, seen),
        (expected,) if accepted == expected.count else (),
    )
