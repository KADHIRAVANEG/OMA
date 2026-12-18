"""Synthetic receiver evidence, not a wire or hardware test."""

import pytest

from oma.receiver_evidence import Receipt, ReceiverPlan, SequenceSpan, missing_spans


def test_plan_fixes_sequence_domain_and_unique_useful_payload_size():
    p = ReceiverPlan(SequenceSpan(100, 106), 56)
    assert p.expected.count == 6 and p.useful_bits_per_packet == 448
    with pytest.raises(ValueError, match="integer endpoints"):
        SequenceSpan(0, True)
    with pytest.raises(ValueError, match="positive integer"):
        ReceiverPlan(p.expected, 0)
    with pytest.raises(ValueError, match="explicitly boolean"):
        Receipt(0, 56, 1)


def test_gaps_include_edges_and_scale_with_observations_not_expected_count():
    huge = SequenceSpan(0, 10**12)
    assert missing_spans(huge, {1, 3}) == (
        SequenceSpan(0, 1),
        SequenceSpan(2, 3),
        SequenceSpan(4, 10**12),
    )
    assert missing_spans(huge, set()) == (huge,)
    with pytest.raises(ValueError, match="outside expected"):
        missing_spans(huge, {10**12})
