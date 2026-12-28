"""Offline length-only controls for known octet-stuffing methods.

No OMA wire format or protocol implementation, hardware or network I/O.
"""

from collections.abc import Sequence


def compact_cobs_octets(body: bytes) -> int:
    """Basic COBS with the paper's optional terminal full-block optimization.

    Excludes the zero delimiter. An empty body has a single code byte.
    """
    runs = body.split(b"\x00")
    full_blocks = sum(len(run) // 254 for run in runs)
    final_run = len(runs[-1])
    omit_terminal_code = final_run > 0 and final_run % 254 == 0
    return len(body) + 1 + full_blocks - int(omit_terminal_code)


def hdlc_escape_octets(body: bytes, *, accm: int) -> int:
    """RFC 1662 octet transparency only, with explicitly selected low-32 ACCM.

    Body includes every already-chosen field and check byte. Excludes flags.
    This does not implement PPP headers, FCS, negotiation or receiving.
    """
    if type(accm) is not int or not 0 <= accm <= 0xFFFFFFFF:
        raise ValueError("ACCM must be a 32-bit unsigned integer")
    return len(body) + sum(v in (0x7D, 0x7E) or (v < 32 and bool(accm & (1 << v))) for v in body)


def delimited_burst_octets(encoded_lengths: Sequence[int], *, share_boundaries: bool) -> int:
    """Count a finite uninterrupted burst with explicit initial/final markers.

    Every nonempty encoded record has one opening/closing marker; in the
    shared profile neighboring records use one common marker. Empty roster
    emits nothing. Delimiter count is independent of stuffing method.
    """
    if type(share_boundaries) is not bool:
        raise ValueError("choose a boolean boundary policy")
    if any(type(n) is not int or n <= 0 for n in encoded_lengths):
        raise ValueError("encoded record lengths must be positive integers")
    count = len(encoded_lengths)
    if not count:
        return 0
    return sum(encoded_lengths) + (count + 1 if share_boundaries else 2 * count)
