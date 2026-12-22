"""Stream normalized receiver records with two bits per planned sequence."""

from collections.abc import Iterable

from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds
from oma.receiver_evidence import ReceiverPlan
from oma.receiver_window import TimedReceipt, WindowReport, classify


def _mark(bits: bytearray, offset: int) -> bool:
    index, bit = divmod(offset, 8)
    mask = 1 << bit
    if bits[index] & mask:
        return False
    bits[index] |= mask
    return True


def bitmap_delivery_bounds(
    plan: ReceiverPlan,
    window: MeterInterval,
    timed: Iterable[TimedReceipt],
    *,
    capture_complete: bool,
    bitmap_budget_bytes: int,
) -> WindowReport:
    """Bound bitmap bytes, not overall memory, parsing performance or capture quality."""
    if type(capture_complete) is not bool:
        raise ValueError("capture completeness must be explicitly boolean")
    size = (plan.expected.count + 7) // 8
    if type(bitmap_budget_bytes) is not int or bitmap_budget_bytes < 2 * size:
        raise ValueError(f"the declared roster requires {2 * size} bitmap bytes")
    definite, possible = bytearray(size), bytearray(size)
    inside = edge = outside = 0
    low = high = 0
    for row in timed:
        relation = classify(window, row.arrival_us)
        if relation == "outside":
            outside += 1
            continue
        if relation == "inside":
            inside += 1
        else:
            edge += 1
        receipt = row.receipt
        if (
            not receipt.integrity_ok
            or receipt.useful_octets != plan.useful_octets_per_packet
            or not plan.expected.start <= receipt.seq < plan.expected.end
        ):
            continue
        offset = receipt.seq - plan.expected.start
        if _mark(possible, offset):
            high += 1
        if relation == "inside" and _mark(definite, offset):
            low += 1
    bits = plan.useful_bits_per_packet
    return WindowReport(
        IntegerBounds(low * bits, (high if capture_complete else plan.expected.count) * bits),
        inside,
        edge,
        outside,
        capture_complete,
    )
