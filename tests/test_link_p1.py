"""Independent record literals and acceptance controls for the local P1 profile."""

import pytest

from oma.link_p1 import MAX_ENCODED, P1Receiver, Receipt, ReceiptKind, encode_record

EPOCH = 0x01020304


def reference_fcs(data: bytes) -> bytes:
    state = 0xFFFFFFFF
    for byte in data:
        for bit in range(8):
            low = (state ^ (byte >> bit)) & 1
            state >>= 1
            if low:
                state ^= 0xEDB88320
    return (state ^ 0xFFFFFFFF).to_bytes(4, "little")


def reference_frame(body: bytes, *, seal: bool = True) -> bytes:
    data = body + reference_fcs(body) if seal else body
    encoded = bytearray([0])
    code_index = 0
    for byte in data:
        if byte == 0:
            encoded[code_index] = len(encoded) - code_index
            code_index = len(encoded)
            encoded.append(0)
        else:
            encoded.append(byte)
    encoded[code_index] = len(encoded) - code_index
    return b"\x00" + bytes(encoded) + b"\x00"


def collect(receiver: P1Receiver, wire: bytes) -> list[Receipt]:
    return [event for byte in wire if (event := receiver.push_octet(byte)) is not None]


def body(payload: bytes, seq: int = 0) -> bytes:
    return bytes([1, 1, 0, len(payload), 1, 2, 3, 4]) + seq.to_bytes(4, "big") + payload


def test_reviewed_literal_vectors() -> None:
    assert encode_record(EPOCH, 0, b"\x00").hex() == ("000301010601010203040101010105e3f3a25900")
    assert encode_record(EPOCH, 255, bytes(range(64))).hex() == (
        "00030101064001020304010102ff440102030405060708090a0b0c0d0e0f101112131415"
        "161718191a1b1c1d1e1f202122232425262728292a2b2c2d2e2f303132333435363738"
        "393a3b3c3d3e3f41dbeba700"
    )


@pytest.mark.parametrize("length", range(1, 65))
def test_independent_length_and_byte_controls(length: int) -> None:
    patterns = (
        bytes(length),
        b"\xff" * length,
        bytes(range(length)),
        bytes(0 if i % 2 == 0 else 0x7E for i in range(length)),
        bytes((i * 37 + length * 11) % 256 for i in range(length)),
    )
    for payload in patterns:
        wire = encode_record(EPOCH, 0, payload)
        assert wire == reference_frame(body(payload))
        assert len(wire) == length + 19
        assert 0 not in wire[1:-1]
        rx = P1Receiver(EPOCH, (payload,))
        assert collect(rx, wire) == [Receipt("unique", 0)]
        assert rx.finish().missing == 0


def test_resealed_wrong_fields_never_consume_slot() -> None:
    rx = P1Receiver(EPOCH, (b"\x00", b"AB", b"\x7e\x00\xff"))
    valid = body(b"\x00")
    corrupt = bytearray(valid + reference_fcs(valid))
    corrupt[-1] ^= 1
    wrong_length = bytearray(valid)
    wrong_length[3] = 2
    wrong_version = bytearray(valid)
    wrong_version[0] = 2
    wrong_type = bytearray(valid)
    wrong_type[1] = 2
    wrong_epoch = bytearray(valid)
    wrong_epoch[7] = 5
    for wire, kind in (
        (reference_frame(bytes(corrupt), seal=False), "fcs"),
        (reference_frame(bytes(wrong_length)), "length"),
        (reference_frame(bytes(wrong_version)), "version_type"),
        (reference_frame(bytes(wrong_type)), "version_type"),
        (reference_frame(bytes(wrong_epoch)), "session"),
        (reference_frame(body(b"\x00", 3)), "sequence"),
        (reference_frame(body(b"X")), "oracle_mismatch"),
    ):
        assert collect(rx, wire)[-1].kind == kind
    events = [
        collect(rx, encode_record(EPOCH, seq, payload))[-1]
        for seq, payload in [(2, b"\x7e\x00\xff"), (0, b"\x00"), (0, b"\x00"), (1, b"AB")]
    ]
    assert events == [
        Receipt("unique", 2),
        Receipt("unique_reordered", 0),
        Receipt("duplicate", 0),
        Receipt("unique_reordered", 1),
    ]
    result = rx.finish()
    assert (result.declared, result.unique, result.reordered_unique, result.missing) == (3, 3, 2, 0)


def test_roster_snapshot_isolation() -> None:
    roster = [b"A", b"B"]
    rx = P1Receiver(EPOCH, roster)
    roster[:] = [b"X", b"Y", b"Z"]
    assert collect(rx, encode_record(EPOCH, 0, b"X"))[-1].kind == "oracle_mismatch"
    assert collect(rx, encode_record(EPOCH, 2, b"Z"))[-1].kind == "sequence"
    assert collect(rx, encode_record(EPOCH, 0, b"A"))[-1] == Receipt("unique", 0)
    assert collect(rx, encode_record(EPOCH, 1, b"B"))[-1] == Receipt("unique", 1)
    assert rx.finish().declared == 2


@pytest.mark.parametrize("roster", [[], [b""], [bytes(65)], [bytearray(b"A")], [1], [b"A"] * 257])
def test_invalid_roster(roster: list[bytes]) -> None:
    with pytest.raises(ValueError):
        P1Receiver(EPOCH, roster)


@pytest.mark.parametrize("epoch", [0, -1, 0x100000000, True])
def test_epoch_bounds(epoch: int) -> None:
    with pytest.raises(ValueError):
        P1Receiver(epoch, [b"A"])
    with pytest.raises(ValueError):
        encode_record(epoch, 0, b"A")


@pytest.mark.parametrize("seq", [-1, 256, True])
def test_encoder_sequence_bounds(seq: int) -> None:
    with pytest.raises(ValueError):
        encode_record(EPOCH, seq, b"A")


def test_maximum_roster_final_slot_and_missing() -> None:
    rx = P1Receiver(EPOCH, (b"A",) * 256)
    assert collect(rx, encode_record(EPOCH, 255, b"A")) == [Receipt("unique", 255)]
    result = rx.finish()
    assert (result.declared, result.unique, result.missing) == (256, 1, 255)


def test_cobs_and_caps_recover_only_on_closed_marker() -> None:
    rx = P1Receiver(EPOCH, [b"A"])
    assert collect(rx, b"\x00\x03\x01\x00") == [Receipt("cobs")]
    assert collect(rx, b"\x01\x00") == [Receipt("decoded_length")]
    assert collect(rx, b"\x01" * (MAX_ENCODED + 1)) == []
    assert collect(rx, b"\x01" * 100000 + b"\x00") == [Receipt("oversized")]
    assert collect(rx, encode_record(EPOCH, 0, b"A"))[-1] == Receipt("unique", 0)
    assert rx.finish().missing == 0


def test_separate_marker_single_boundary_loss() -> None:
    rx = P1Receiver(EPOCH, (b"A", b"B"))
    a = encode_record(EPOCH, 0, b"A")
    b = encode_record(EPOCH, 1, b"B")
    assert collect(rx, a + b[1:]) == [Receipt("unique", 0), Receipt("unique", 1)]
    assert rx.finish().missing == 0


@pytest.mark.parametrize(
    "prefix, tail",
    [
        (b"AA", "unsynchronized"),
        (b"\x00", "between_markers"),
        (b"\x00\x01", "pending"),
        (b"\x00" + b"\x01" * 82, "discarding"),
    ],
)
def test_end_tail_never_delivers(prefix: bytes, tail: str) -> None:
    rx = P1Receiver(EPOCH, [b"A"])
    assert collect(rx, prefix) == []
    report = rx.finish()
    assert report.tail.kind == tail
    assert report.missing == 1
    with pytest.raises(RuntimeError):
        rx.finish()
    with pytest.raises(RuntimeError):
        rx.push_octet(0)


@pytest.mark.parametrize("payload", [b"", b"A" * 65, bytearray(b"A"), 1])
def test_encoder_payload_validation(payload: bytes) -> None:
    with pytest.raises(ValueError):
        encode_record(EPOCH, 0, payload)


def test_last_marker_required_and_clean_empty_segment() -> None:
    rx = P1Receiver(EPOCH, (b"A", b"B"))
    first = encode_record(EPOCH, 0, b"A")
    second = encode_record(EPOCH, 1, b"B")
    assert collect(rx, first + second[:-1]) == [Receipt("unique", 0), Receipt("empty")]
    result = rx.finish()
    assert result.tail.kind == "pending"
    assert (result.unique, result.missing) == (1, 1)


def test_single_missing_boundary_other_side() -> None:
    rx = P1Receiver(EPOCH, (b"A", b"B"))
    first = encode_record(EPOCH, 0, b"A")
    second = encode_record(EPOCH, 1, b"B")
    assert collect(rx, first[:-1] + second) == [Receipt("unique", 0), Receipt("unique", 1)]
    assert rx.finish().missing == 0


def test_double_marker_loss_at_maximum_cap() -> None:
    payload = bytes(range(64))
    rx = P1Receiver(EPOCH, (payload, payload))
    first = encode_record(EPOCH, 0, payload)
    second = encode_record(EPOCH, 1, payload)
    assert collect(rx, first[:-1] + second[1:]) == [Receipt("oversized")]
    assert collect(rx, second)[-1] == Receipt("unique", 1)
    assert rx.finish().missing == 1


def test_finite_stream_single_octet_loss_and_inserted_marker_localization() -> None:
    # Four distinct payloads and independent encoded records. Expectations
    # come from the location of the injected fault, not scanner output.
    payloads = (b"\x00", b"\xff" * 16, bytes(range(32)), bytes(range(64)))
    frames = tuple(reference_frame(body(payload, i)) for i, payload in enumerate(payloads))
    assert [len(frame) for frame in frames] == [20, 35, 51, 83]
    starts = [0, 20, 55, 106]
    stream = b"".join(frames)
    assert len(stream) == 189
    expected = set(range(4))

    def check(wire: bytes, lost: set[int], pending: bool = False) -> None:
        receiver = P1Receiver(EPOCH, payloads)
        events = collect(receiver, wire)
        unique = [e.sequence for e in events if e.kind in ("unique", "unique_reordered")]
        assert unique == sorted(expected - lost)
        assert not any(e.kind == "duplicate" for e in events)
        result = receiver.finish()
        assert (result.unique, result.missing) == (4 - len(lost), len(lost))
        assert result.tail.kind == ("pending" if pending else "between_markers")

    loss_counts = [0, 0]
    for deleted in range(len(stream)):
        lost = set()
        for i, (start, frame) in enumerate(zip(starts, frames, strict=True)):
            end = start + len(frame) - 1
            if start < deleted < end or deleted in (0, len(stream) - 1) and start <= deleted <= end:
                lost.add(i)
        assert len(lost) <= 1
        check(stream[:deleted] + stream[deleted + 1 :], lost, deleted == len(stream) - 1)
        loss_counts[len(lost)] += 1
    assert loss_counts == [6, 183]

    insertion_counts = [0, 0]
    for cut in range(len(stream) + 1):
        lost = {
            i
            for i, (start, frame) in enumerate(zip(starts, frames, strict=True))
            if start + 1 < cut < start + len(frame) - 1
        }
        check(stream[:cut] + b"\x00" + stream[cut:], lost)
        insertion_counts[len(lost)] += 1
    assert insertion_counts == [13, 177]


@pytest.mark.parametrize(
    "second_length,combined,diagnostic", [(31, 81, "fcs"), (32, 82, "oversized")]
)
def test_double_boundary_loss_at_exact_cap_with_intact_following_record(
    second_length: int, combined: int, diagnostic: ReceiptKind
) -> None:
    payloads = (b"A" * 16, b"B" * second_length, b"C")
    a, b, c = (reference_frame(body(payload, i)) for i, payload in enumerate(payloads))
    assert len(a) + len(b) - 4 == combined
    receiver = P1Receiver(EPOCH, payloads)
    assert collect(receiver, a[:-1] + b[1:] + c) == [
        Receipt(diagnostic),
        Receipt("empty"),
        Receipt("unique", 2),
    ]
    result = receiver.finish()
    assert (result.unique, result.missing, result.tail.kind) == (1, 2, "between_markers")
