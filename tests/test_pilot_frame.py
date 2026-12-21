import zlib

import pytest

from oma.pilot_frame import FRAME_OVERHEAD, MAX_USEFUL_OCTETS, PilotFrame, inspect_frame


def test_network_order_and_byte_boundary() -> None:
    covered = bytes.fromhex("4f4d413101020304050607081112131415161718ff00")
    expected = covered + zlib.crc32(covered).to_bytes(4, "big")
    frame = PilotFrame(0x0102030405060708, 0x1112131415161718, b"\xff\x00")
    assert frame.encode() == expected
    assert len(expected) == FRAME_OVERHEAD + 2
    obs = inspect_frame(expected, stream_id=frame.stream_id)
    assert (obs.sequence, obs.useful_octets, obs.integrity_ok) == (frame.sequence, 2, True)


@pytest.mark.parametrize("index", [15, 20, -1])
def test_checksum_failure_never_becomes_verified_delivery(index: int) -> None:
    raw = bytearray(PilotFrame(3, 99, b"pilot").encode())
    raw[index] ^= 1
    assert inspect_frame(bytes(raw), stream_id=3).integrity_ok is False


def test_foreign_stream_and_bad_tag_rejected() -> None:
    data = PilotFrame(4, 90, b"x").encode()
    with pytest.raises(ValueError, match="does not match"):
        inspect_frame(data, stream_id=3)
    with pytest.raises(ValueError, match="does not match"):
        inspect_frame(b"x" + data[1:], stream_id=4)


def test_bounds_do_not_wrap_or_reinterpret_empty_payload() -> None:
    with pytest.raises(ValueError, match="unsigned 64-bit"):
        PilotFrame(3, 2**64, b"x")
    with pytest.raises(ValueError, match="length"):
        PilotFrame(3, 0, b"")
    data = PilotFrame(3, 2**64 - 1, bytes(MAX_USEFUL_OCTETS)).encode()
    assert len(data) == 1472
    assert inspect_frame(data, stream_id=3).integrity_ok
    with pytest.raises(ValueError, match="length"):
        inspect_frame(data + b"x", stream_id=3)
