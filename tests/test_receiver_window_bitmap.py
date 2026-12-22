from itertools import permutations

import pytest

from oma.meter_coverage import MeterInterval
from oma.pilot_deadline import TimeBounds
from oma.receiver_evidence import Receipt, ReceiverPlan, SequenceSpan
from oma.receiver_window import TimedReceipt, delivery_bounds
from oma.receiver_window_bitmap import bitmap_delivery_bounds


def test_bitmap_matches_reference_for_every_arrival_order_and_both_coverage_states() -> None:
    plan = ReceiverPlan(SequenceSpan(100, 109), 4)
    window = MeterInterval(10, 20)
    rows = (
        TimedReceipt(TimeBounds(9, 10), Receipt(100, 4, True)),
        TimedReceipt(TimeBounds(11, 12), Receipt(100, 4, True)),
        TimedReceipt(TimeBounds(19, 20), Receipt(108, 4, True)),
        TimedReceipt(TimeBounds(20, 20), Receipt(107, 4, True)),
        TimedReceipt(TimeBounds(12, 12), Receipt(101, 4, False)),
        TimedReceipt(TimeBounds(13, 13), Receipt(103, 5, True)),
        TimedReceipt(TimeBounds(14, 14), Receipt(109, 4, True)),
    )
    for order in permutations(rows):
        for complete in (False, True):
            expected = delivery_bounds(plan, window, order, capture_complete=complete)
            assert (
                bitmap_delivery_bounds(
                    plan, window, iter(order), capture_complete=complete, bitmap_budget_bytes=4
                )
                == expected
            )


def test_budget_depends_on_roster_not_rows_and_checks_before_reading() -> None:
    plan = ReceiverPlan(SequenceSpan(100, 2_071_924), 4)
    window = MeterInterval(10, 20)

    def must_not_read():
        raise AssertionError("input read before budget was checked")
        yield

    with pytest.raises(ValueError, match="517956 bitmap bytes"):
        bitmap_delivery_bounds(
            plan, window, must_not_read(), capture_complete=False, bitmap_budget_bytes=517955
        )
    records = (TimedReceipt(TimeBounds(10, 10), Receipt(2_071_923, 4, True)) for _ in range(100))
    report = bitmap_delivery_bounds(
        plan, window, records, capture_complete=False, bitmap_budget_bytes=517956
    )
    assert (report.useful_bits.lo, report.useful_bits.hi) == (32, 2_071_824 * 32)
    assert report.inside_records == 100
