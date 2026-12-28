"""Bounded finite byte-stream reference, not an OMA Link receiver."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MarkerScan:
    candidates: tuple[bytes, ...]
    oversized_closed: int
    empty_segments: int
    preamble_octets: int
    incomplete_tail_octets: int


def scan_marker_burst(wire: bytes, marker: int, encoded_cap: int) -> MarkerScan:
    """Inspect closed marker-separated candidates under a per-candidate cap.

    Ignore bytes before the first marker and withhold any unterminated tail.
    An over-cap candidate is discarded through its next marker; at most
    encoded_cap bytes of that candidate are buffered. Counts describe a
    finite supplied byte string, not live memory/time bounds or valid frames.
    """
    if type(marker) is not int or not 0 <= marker <= 255:
        raise ValueError("marker must be an octet")
    if type(encoded_cap) is not int or encoded_cap <= 0:
        raise ValueError("encoded cap must be a positive integer")

    synchronized = False
    pending = bytearray()
    size = 0
    candidates = []
    oversized_closed = empty_segments = preamble = 0
    for octet in wire:
        if octet == marker:
            if synchronized:
                if size > encoded_cap:
                    oversized_closed += 1
                elif size == 0:
                    empty_segments += 1
                else:
                    candidates.append(bytes(pending))
            synchronized = True
            pending.clear()
            size = 0
        elif not synchronized:
            preamble += 1
        else:
            size += 1
            if size <= encoded_cap:
                pending.append(octet)
            elif size == encoded_cap + 1:
                pending.clear()

    return MarkerScan(tuple(candidates), oversized_closed, empty_segments, preamble, size)
