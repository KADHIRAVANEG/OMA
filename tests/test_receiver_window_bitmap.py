import subprocess
import sys
from itertools import permutations
from pathlib import Path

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


def test_existing_cli_agrees_and_does_not_emit_a_partial_result(tmp_path: Path) -> None:
    fixture = (
        Path(__file__).parents[1] / "docs/research/fixtures/pilot-receiver-window-synthetic.csv"
    )
    capture = [
        "--capture",
        "synthetic-a",
        "--direction",
        "forward",
        "--epoch",
        "synthetic-common",
        "--start-us",
        "1000",
        "--end-us",
        "2000",
        "--first-seq",
        "100",
        "--end-seq",
        "106",
        "--useful-octets",
        "40",
        "--complete-capture",
    ]
    base = [sys.executable, "-m", "oma.receiver_window_io"]
    stream = ["--bitmap-budget-bytes", "2"]
    exact = subprocess.run(
        [*base, str(fixture), *capture], text=True, capture_output=True, check=True
    )
    bounded = subprocess.run(
        [*base, str(fixture), *capture, *stream], text=True, capture_output=True, check=True
    )
    assert bounded.stdout == exact.stdout
    broken = tmp_path / "broken.csv"
    broken.write_text(fixture.read_text() + "bad,late,row\n")
    rejected = subprocess.run(
        [*base, str(broken), *capture, *stream], text=True, capture_output=True
    )
    assert rejected.returncode == 2 and not rejected.stdout
    assert "capture scope" in rejected.stderr
