from itertools import product

import pytest

from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds, Observation, qualification
from oma.pilot_deadline import TimeBounds
from oma.receiver_evidence import Receipt, ReceiverPlan, SequenceSpan
from oma.receiver_window import TimedReceipt, classify, delivery_bounds


@pytest.mark.parametrize(
    ("lo", "hi", "state"),
    [
        (99, 99, "outside"),
        (99, 100, "edge_uncertain"),
        (100, 100, "inside"),
        (199, 199, "inside"),
        (199, 200, "edge_uncertain"),
        (200, 200, "outside"),
        (98, 201, "edge_uncertain"),
    ],
)
def test_half_open_boundary(lo, hi, state):
    assert classify(MeterInterval(100, 200), TimeBounds(lo, hi)) == state


def test_interval_contains_every_assignment_and_deduplicates_cross_edge_receipt():
    window = MeterInterval(1, 3)
    plan = ReceiverPlan(SequenceSpan(10, 14), 4)
    rows = (
        TimedReceipt(TimeBounds(0, 1), Receipt(10, 4, True)),
        TimedReceipt(TimeBounds(2, 3), Receipt(11, 4, True)),
        TimedReceipt(TimeBounds(1, 1), Receipt(11, 4, True)),
        TimedReceipt(TimeBounds(2, 2), Receipt(12, 4, False)),
        TimedReceipt(TimeBounds(0, 3), Receipt(13, 5, True)),
    )
    for complete in (True, False):
        result = delivery_bounds(plan, window, rows, capture_complete=complete)
        sizes = set()
        for assign in product(*(range(row.arrival_us.lo, row.arrival_us.hi + 1) for row in rows)):
            valid = {
                row.receipt.seq
                for time, row in zip(assign, rows, strict=True)
                if 1 <= time < 3 and row.receipt.integrity_ok and row.receipt.useful_octets == 4
            }
            sizes.add(32 * len(valid))
        assert result.useful_bits.lo == min(sizes) == 32
        assert result.useful_bits.hi == (max(sizes) if complete else 128)
        assert result.edge_uncertain_records == 3


def test_empty_incomplete_capture_cannot_prove_zero_delivery():
    plan = ReceiverPlan(SequenceSpan(100, 103), 40)
    window = MeterInterval(1, 3)
    assert delivery_bounds(plan, window, (), capture_complete=True).useful_bits == IntegerBounds(
        0, 0
    )
    assert delivery_bounds(plan, window, (), capture_complete=False).useful_bits == IntegerBounds(
        0, 960
    )


def test_point_assignment_can_false_pass_the_directional_service_floor():
    plan = ReceiverPlan(SequenceSpan(0, 3), 40)
    window = MeterInterval(100, 1100)
    timed = (
        TimedReceipt(TimeBounds(100, 100), Receipt(0, 40, True)),
        TimedReceipt(TimeBounds(400, 400), Receipt(1, 40, True)),
        TimedReceipt(TimeBounds(1099, 1100), Receipt(2, 40, True)),
    )
    fiber = delivery_bounds(plan, window, timed, capture_complete=True)
    exact = IntegerBounds(960, 960)
    copper = Observation(1000, exact, exact, True)
    accepted_point = Observation(1000, exact, exact, True)
    bounded = Observation(1000, fiber.useful_bits, exact, True)
    limits = {"minimum_bps": 800_000, "tolerance_ppm": 5000}
    assert qualification(copper, accepted_point, **limits) == ()
    assert qualification(copper, bounded, **limits) == (
        "forward_below_minimum_rate",
        "forward_rates_not_matched",
    )
