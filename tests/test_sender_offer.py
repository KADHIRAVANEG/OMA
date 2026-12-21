import pytest

from oma.receiver_evidence import SequenceSpan
from oma.sender_offer import SendAttempt, audit_sender_offer


def test_different_failures_do_not_become_link_loss_or_change_roster() -> None:
    plan = SequenceSpan(100, 106)
    result = audit_sender_offer(
        plan,
        4,
        (
            SendAttempt(100, 28, "returned", 28),
            SendAttempt(101, 28, "returned", 27),
            SendAttempt(102, 28, "error", None),
            SendAttempt(103, 28, "unknown", None),
            SendAttempt(105, 29, "returned", 29),
        ),
    )
    assert result.accepted_at_application == 1
    assert result.wrong_datagram_size == (101, 105)
    assert result.send_errors == (102,)
    assert result.unknown_results == (103,)
    assert result.unobserved == (SequenceSpan(104, 105),)
    assert result.usable_sender_ranges == ()


def test_exact_nonwrapping_offer_yields_the_original_roster() -> None:
    seq = 2**64 - 1
    plan = SequenceSpan(seq, seq + 1)
    result = audit_sender_offer(plan, 4, (SendAttempt(seq, 28, "returned", 28),))
    assert result.usable_sender_ranges == (plan,)


def test_retries_and_out_of_roster_attempts_are_refused() -> None:
    plan = SequenceSpan(100, 101)
    accepted = SendAttempt(100, 28, "returned", 28)
    for attempts in [(accepted, accepted), (accepted, SendAttempt(101, 28, "error", None))]:
        with pytest.raises(ValueError, match="duplicate or out-of-roster"):
            audit_sender_offer(plan, 4, attempts)
