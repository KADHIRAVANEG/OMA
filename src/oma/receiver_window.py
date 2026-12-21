"""Bound useful delivery inside an accepted half-open capture window."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds
from oma.pilot_deadline import TimeBounds
from oma.receiver_evidence import Receipt, ReceiverPlan, assess_delivery


@dataclass(frozen=True)
class TimedReceipt:
    arrival_us: TimeBounds
    receipt: Receipt


WindowClass = Literal["inside", "edge_uncertain", "outside"]


def classify(window: MeterInterval, time: TimeBounds) -> WindowClass:
    """Keep closed timestamp uncertainty separate from half-open window ownership."""
    if time.hi < window.start_us or time.lo >= window.end_us:
        return "outside"
    if window.start_us <= time.lo and time.hi < window.end_us:
        return "inside"
    return "edge_uncertain"


@dataclass(frozen=True)
class WindowReport:
    useful_bits: IntegerBounds
    inside_records: int
    edge_uncertain_records: int
    outside_records: int
    capture_complete: bool


def delivery_bounds(
    plan: ReceiverPlan,
    window: MeterInterval,
    timed: tuple[TimedReceipt, ...],
    *,
    capture_complete: bool,
) -> WindowReport:
    """Reuse sequence/size/integrity rules; never assert a service verdict.

    capture_complete requires positive evidence that every possibly in-window
    valid receipt would appear in the input, including uncertain edges.
    """
    if type(capture_complete) is not bool:
        raise ValueError("capture completeness must be explicitly boolean")
    inside, possible = [], []
    edge = outside = 0
    for row in timed:
        relation = classify(window, row.arrival_us)
        if relation == "outside":
            outside += 1
            continue
        if relation == "inside":
            inside.append(row.receipt)
        else:
            edge += 1
        possible.append(row.receipt)
    low = assess_delivery(plan, tuple(inside), capture_complete=True).useful_bits.lo
    high = assess_delivery(plan, tuple(possible), capture_complete=capture_complete).useful_bits.hi
    return WindowReport(IntegerBounds(low, high), len(inside), edge, outside, capture_complete)
