"""Count bounded packet-free windows at one named sender observation point."""

from collections.abc import Iterable

from oma.sender_burst import Capture


def _union_size(ranges: Iterable[tuple[int, int]]) -> int:
    """Cardinality of the union of inclusive integer intervals."""
    count = 0
    last_end: int | None = None
    for start, end in sorted(ranges):
        if start > end or (last_end is not None and end <= last_end):
            continue
        fresh_start = start if last_end is None else max(start, last_end + 1)
        count += end - fresh_start + 1
        last_end = end
    return count


def empty_starts(capture: Capture, *, width_us: int) -> tuple[int, int]:
    """Bound the count of wholly observed empty windows on the integer grid."""
    if type(width_us) is not int or not 0 < width_us <= capture.duration_us:
        raise ValueError("window width must be a positive integer within the capture")
    exclusions = capture.exclusions()
    if exclusions:
        raise ValueError(", ".join(exclusions))
    first, last = capture.start_us, capture.stop_us - width_us

    def occupied(certain: bool) -> int:
        starts = (event.starts(width_us, certain=certain) for event in capture.events)
        return _union_size((max(first, lo), min(last, hi)) for lo, hi, _ in starts)

    total = last - first + 1
    return total - occupied(False), total - occupied(True)
