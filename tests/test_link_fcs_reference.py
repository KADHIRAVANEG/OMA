"""Finite decoded-byte controls against independent CRC arithmetic."""

import binascii

import pytest

from oma.link_fcs_reference import append_fcs16, append_fcs32, valid_fcs16, valid_fcs32
from oma.link_framing_reference import compact_cobs_octets, hdlc_escape_octets


def reflect(value, width):
    return int(f"{value:0{width}b}"[::-1], 2)


def independent_fcs16(body):
    # Different orientation and stdlib algorithm: reverse input bits,
    # normal polynomial/initial register, reverse and complement output.
    normal = binascii.crc_hqx(bytes(reflect(v, 8) for v in body), 0xFFFF)
    return (reflect(normal, 16) ^ 0xFFFF).to_bytes(2, "little")


def independent_fcs32(body):
    # Different bit orientation, bit-by-bit normal polynomial.
    state = 0xFFFFFFFF
    for octet in body:
        state ^= reflect(octet, 8) << 24
        for _ in range(8):
            state = ((state << 1) ^ (0x04C11DB7 if state & 0x80000000 else 0)) & 0xFFFFFFFF
    return (reflect(state, 32) ^ 0xFFFFFFFF).to_bytes(4, "little")


def test_standard_check_vector():
    assert append_fcs16(b"123456789") == b"123456789\x6e\x90"
    assert append_fcs32(b"123456789") == b"123456789\x26\x39\xf4\xcb"


@pytest.mark.parametrize(
    "body", [b"", b"\x00" * 72, b"\x7e" * 72, bytes(range(72)), bytes(range(256))]
)
def test_independent_orientations(body):
    short = append_fcs16(body)
    long = append_fcs32(body)
    assert short == body + independent_fcs16(body)
    assert long == body + independent_fcs32(body)
    assert valid_fcs16(short)
    assert valid_fcs32(long)


@pytest.mark.parametrize(
    ("append", "valid", "width"),
    [(append_fcs16, valid_fcs16, 2), (append_fcs32, valid_fcs32, 4)],
)
def test_every_single_bit_fault_in_exact_decoded_fixture(append, valid, width):
    body = bytes(range(72))
    record = append(body)
    assert len(record) == 72 + width
    for i in range(len(record)):
        for bit in range(8):
            flipped = record[:i] + bytes([record[i] ^ (1 << bit)]) + record[i + 1 :]
            assert not valid(flipped)
    # A checksum-valid stale/duplicate or substituted record is not the
    # intended identity. Test acceptance and exact intended bytes separately.
    unrelated = append(bytes(reversed(body)))
    assert valid(unrelated)
    assert unrelated != record
    assert not valid(record[:-1])
    assert not valid(b"\x00" * (width - 1))


def test_same_precheck_body_overhead_control():
    body = bytes(range(72))
    short, long = append_fcs16(body), append_fcs32(body)
    assert short[-2:].hex() == "570d"
    assert long[-4:].hex() == "f7d4e01d"
    assert (compact_cobs_octets(short), compact_cobs_octets(long)) == (75, 77)
    assert (hdlc_escape_octets(short, accm=0), hdlc_escape_octets(long, accm=0)) == (74, 76)
    assert (
        hdlc_escape_octets(short, accm=0xFFFFFFFF),
        hdlc_escape_octets(long, accm=0xFFFFFFFF),
    ) == (107, 109)


@pytest.mark.parametrize(
    ("octet", "trailers", "quoted_counts"),
    [(0x37, ("1a16", "254ef557"), (76, 76)), (0xA4, ("679e", "1b15ce17"), (74, 79))],
)
def test_check_width_does_not_fix_the_quoted_length_delta(octet, trailers, quoted_counts):
    body = bytes([octet]) * 72
    short, long = append_fcs16(body), append_fcs32(body)
    assert short[-2:] == independent_fcs16(body) == bytes.fromhex(trailers[0])
    assert long[-4:] == independent_fcs32(body) == bytes.fromhex(trailers[1])
    assert (compact_cobs_octets(short), compact_cobs_octets(long)) == (75, 77)
    assert (
        hdlc_escape_octets(short, accm=0xFFFFFFFF),
        hdlc_escape_octets(long, accm=0xFFFFFFFF),
    ) == quoted_counts
