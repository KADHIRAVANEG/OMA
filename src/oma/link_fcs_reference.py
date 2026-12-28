"""Known FCS controls on decoded opaque bytes, not an OMA protocol."""

import binascii


def _fcs16_state(data: bytes) -> int:
    state = 0xFFFF
    for octet in data:
        state ^= octet
        for _ in range(8):
            state = (state >> 1) ^ (0x8408 if state & 1 else 0)
    return state


def append_fcs16(body: bytes) -> bytes:
    """RFC 1662 Appendix C.2 arithmetic, with low octet first."""
    return body + (_fcs16_state(body) ^ 0xFFFF).to_bytes(2, "little")


def append_fcs32(body: bytes) -> bytes:
    """RFC 1662 Appendix C.3 arithmetic, with low octet first."""
    return body + binascii.crc32(body).to_bytes(4, "little")


def valid_fcs16(record: bytes) -> bool:
    """Check the decoded record's residual, not its length/identity."""
    return len(record) >= 2 and _fcs16_state(record) == 0xF0B8


def valid_fcs32(record: bytes) -> bool:
    """Check the decoded record's residual, not its length/identity."""
    # binascii.crc32 returns the complemented register.
    return len(record) >= 4 and binascii.crc32(record) == 0x2144DF1C
