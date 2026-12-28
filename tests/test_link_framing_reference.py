"""Exact byte-count controls for published framing methods, no wire I/O."""

from itertools import product

import pytest

from oma.link_framing_reference import (
    compact_cobs_octets,
    delimited_burst_octets,
    hdlc_escape_octets,
)


def independent_cobs(body):
    # Build actual code blocks by walking a sentinel-terminated body.
    # Drop a sole phantom-empty block only after a full nonzero block.
    blocks = []
    pending = bytearray()
    for octet in body + b"\x00":
        if octet == 0:
            blocks.append(bytes([len(pending) + 1]) + pending)
            pending.clear()
        else:
            pending.append(octet)
            if len(pending) == 254:
                blocks.append(b"\xff" + pending)
                pending.clear()
    if len(blocks) >= 2 and blocks[-1] == b"\x01" and blocks[-2][0] == 255:
        blocks.pop()
    return b"".join(blocks)


@pytest.mark.parametrize(
    ("body", "wire"),
    [
        (b"", b"\x01"),
        (b"\x00", b"\x01\x01"),
        (b"\x61\x00\x62", b"\x02a\x02b"),
        (b"a" * 253, b"\xfe" + b"a" * 253),
        (b"a" * 254, b"\xff" + b"a" * 254),
        (b"a" * 254 + b"\x00", b"\xff" + b"a" * 254 + b"\x01\x01"),
        (b"a" * 255, b"\xff" + b"a" * 254 + b"\x02a"),
        (b"a" * 508, (b"\xff" + b"a" * 254) * 2),
        (b"\x00" + b"a" * 254, b"\x01\xff" + b"a" * 254),
    ],
)
def test_compact_cobs_exact_boundary_vectors(body, wire):
    assert independent_cobs(body) == wire
    assert compact_cobs_octets(body) == len(wire)


def test_cobs_exhaustive_short_and_long_run_boundaries():
    bodies = [bytes(p) for n in range(8) for p in product((0, 1, 126), repeat=n)]
    bodies += [
        b"a" * a + b"\x00" * z + b"b" * b
        for a, z, b in product((0, 253, 254, 255, 508), (0, 1, 2), (0, 253, 254, 255, 508))
    ]
    for body in bodies:
        expected = independent_cobs(body)
        assert 0 not in expected
        assert compact_cobs_octets(body) == len(expected)
        n = len(body)
        assert len(expected) <= n + max(1, (n + 253) // 254)


def test_hdlc_minimum_and_full_control_mask_against_direct_escape():
    body = bytes(range(256))
    for accm in (0, 0xFFFFFFFF, 1 << 17):
        fixed = {0x7D, 0x7E} | {v for v in range(32) if accm & (1 << v)}
        output = b"".join(bytes((0x7D, v ^ 0x20)) if v in fixed else bytes((v,)) for v in body)
        assert hdlc_escape_octets(body, accm=accm) == len(output)
    assert hdlc_escape_octets(body, accm=0) == 258
    assert hdlc_escape_octets(body, accm=0xFFFFFFFF) == 290


def test_equal_bodies_and_boundary_policy():
    for data, lengths in (
        (bytes([0x41]) * 74, (75, 74, 74)),
        (bytes([0x7E]) * 74, (75, 148, 148)),
        (bytes(74), (75, 74, 148)),
        (bytes(range(74)), (75, 74, 106)),
    ):
        assert (
            compact_cobs_octets(data),
            hdlc_escape_octets(data, accm=0),
            hdlc_escape_octets(data, accm=0xFFFFFFFF),
        ) == lengths
    assert delimited_burst_octets([75] * 100, share_boundaries=True) == 7601
    assert delimited_burst_octets([75] * 100, share_boundaries=False) == 7700
    assert delimited_burst_octets([], share_boundaries=True) == 0
    assert delimited_burst_octets([75], share_boundaries=True) == 77


@pytest.mark.parametrize("bad", [-1, 2**32, True, 1.0])
def test_invalid_accm(bad):
    with pytest.raises(ValueError):
        hdlc_escape_octets(b"a", accm=bad)


@pytest.mark.parametrize("bad", [[0], [-1], [True], [1.0]])
def test_invalid_lengths(bad):
    with pytest.raises(ValueError):
        delimited_burst_octets(bad, share_boundaries=True)
