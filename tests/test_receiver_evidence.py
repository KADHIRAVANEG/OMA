"""Synthetic receiver evidence, not a wire or hardware test."""

import pytest

from oma.receiver_evidence import (
    Receipt,
    ReceiverPlan,
    SequenceSpan,
    assess_delivery,
    missing_spans,
)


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


def test_duplicates_do_not_restore_missing_payload_and_unknown_coverage_widens():
    plan = ReceiverPlan(SequenceSpan(0, 3), 56)
    records = (Receipt(0, 56, True), Receipt(0, 56, True), Receipt(2, 56, True))
    exact = assess_delivery(plan, records, capture_complete=True)
    partial = assess_delivery(plan, records, capture_complete=False)
    assert exact.duplicate_receipts == partial.duplicate_receipts == 1
    assert (exact.useful_bits.lo, exact.useful_bits.hi) == (896, 896)
    assert (partial.useful_bits.lo, partial.useful_bits.hi) == (896, 1344)
    assert (partial.missing_packets.lo, partial.missing_packets.hi) == (0, 1)


def test_invalid_records_do_not_poison_a_later_valid_copy_or_inflate_missing_counts():
    plan = ReceiverPlan(SequenceSpan(10, 12), 56)
    records = (
        Receipt(9, 56, True),
        Receipt(10, 56, False),
        Receipt(11, 55, True),
        Receipt(10, 56, True),
        Receipt(10, 56, True),
    )
    result = assess_delivery(plan, records, capture_complete=True)
    assert (result.outside_range, result.invalid_integrity, result.wrong_size) == (1, 1, 1)
    assert result.duplicate_receipts == 1
    assert result.useful_bits.lo == 448
    assert result.unverified_spans == (SequenceSpan(11, 12),)


def test_first_observations_below_high_water_do_not_count_duplicate_reordering():
    plan = ReceiverPlan(SequenceSpan(0, 4), 1)
    records = tuple(Receipt(seq, 1, True) for seq in (0, 3, 2, 2, 1))
    evidence = assess_delivery(plan, records, capture_complete=True)
    assert evidence.first_observations_below_high_water == 2
    assert evidence.duplicate_receipts == 1
    assert evidence.missing_packets.hi == 0
