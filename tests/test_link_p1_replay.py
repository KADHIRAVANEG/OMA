"""Independent complete-record decode and matched framing evidence."""

import binascii
import hashlib
import json
import struct

import pytest

from oma.link_p1 import P1Receiver, encode_record
from oma.link_p1_replay import DecodedRecord, decode_complete, evaluate, main

EPOCH = 0x01020304


def test_independent_decoder_literal_and_boundary_vectors() -> None:
    assert decode_complete(bytes.fromhex("000301010601010203040101010105e3f3a25900")) == (
        DecodedRecord(EPOCH, 0, b"\x00")
    )
    assert decode_complete(encode_record(0xFFFFFFFF, 255, bytes(range(64)))) == (
        DecodedRecord(0xFFFFFFFF, 255, bytes(range(64)))
    )


def test_independent_rejection_of_incomplete_and_corrupt_records() -> None:
    wire = encode_record(EPOCH, 0, bytes(range(64)))
    for cut in range(1, len(wire)):
        with pytest.raises(ValueError):
            decode_complete(wire[:cut])
    for index in range(1, len(wire) - 1):
        for bit in range(8):
            bad = bytearray(wire)
            bad[index] ^= 1 << bit
            with pytest.raises(ValueError):
                decode_complete(bytes(bad))


def test_structural_decode_is_not_roster_acceptance() -> None:
    wire = encode_record(EPOCH, 0, b"B")
    assert decode_complete(wire).payload == b"B"
    receiver = P1Receiver(EPOCH, (b"A",))
    events = [event for byte in wire if (event := receiver.push_octet(byte)) is not None]
    assert events[0].kind == "oracle_mismatch"
    assert receiver.finish().missing == 1


def test_comparative_roster_is_complete_and_varies_by_pattern() -> None:
    rows = evaluate()
    assert len(rows) == len({(r.length, r.pattern) for r in rows}) == 320
    assert all(r.p1_octets == r.length + 19 for r in rows)
    assert all(r.minimum_quote_octets <= r.all_low32_quote_octets for r in rows)
    assert any(r.p1_octets > r.minimum_quote_octets for r in rows)
    assert any(r.p1_octets < r.minimum_quote_octets for r in rows)
    assert all(r.p1_octets < r.all_low32_quote_octets for r in rows)
    assert sum(r.length for r in rows) == 10400
    assert sum(r.p1_octets for r in rows) == 16480
    assert sum(r.minimum_quote_octets for r in rows) == 17211
    assert sum(r.all_low32_quote_octets for r in rows) == 25850
    assert sum(r.p1_octets < r.minimum_quote_octets for r in rows) == 61
    assert sum(r.p1_octets == r.minimum_quote_octets for r in rows) == 27
    assert sum(r.p1_octets > r.minimum_quote_octets for r in rows) == 232


def test_cli_deterministic_replay(tmp_path) -> None:
    path = tmp_path / "reference.json"
    assert main(["--output", str(path)]) == 0
    expected = path.read_bytes()
    assert main(["--output", str(path)]) == 0
    assert path.read_bytes() == expected
    assert hashlib.sha256(expected).hexdigest() == (
        "5baa68676f53129484b792f643f46f10382966abb22143afe7a13ee864ee2dab"
    )
    data = json.loads(expected)
    assert len(data["rows"]) == 320


@pytest.mark.parametrize(
    "fields",
    [
        (2, 1, 1, EPOCH, 0),
        (1, 2, 1, EPOCH, 0),
        (1, 1, 2, EPOCH, 0),
        (1, 1, 1, 0, 0),
        (1, 1, 1, EPOCH, 256),
    ],
)
def test_complete_decoder_resealed_invalid_fields(fields: tuple[int, ...]) -> None:
    body = struct.pack(">BBHII", *fields) + b"A"
    codeword = body + binascii.crc32(body).to_bytes(4, "little")
    wire = b"\x00" + b"".join(bytes([len(r) + 1]) + r for r in codeword.split(b"\x00")) + b"\x00"
    with pytest.raises(ValueError):
        decode_complete(wire)
