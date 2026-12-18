"""Synthetic receiver evidence, not a wire or hardware test."""

import pytest

from oma.receiver_evidence import Receipt, ReceiverPlan, SequenceSpan


def test_plan_fixes_sequence_domain_and_unique_useful_payload_size():
    p = ReceiverPlan(SequenceSpan(100, 106), 56)
    assert p.expected.count == 6 and p.useful_bits_per_packet == 448
    with pytest.raises(ValueError, match="integer endpoints"):
        SequenceSpan(0, True)
    with pytest.raises(ValueError, match="positive integer"):
        ReceiverPlan(p.expected, 0)
    with pytest.raises(ValueError, match="explicitly boolean"):
        Receipt(0, 56, 1)
