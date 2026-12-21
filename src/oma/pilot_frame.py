"""Offline byte framing for a controlled Gigabit pilot workload."""

import struct
import zlib
from dataclasses import dataclass

_TAG = b"OMA1"
_HEADER = struct.Struct("!4sQQ")
_CRC = struct.Struct("!I")
FRAME_OVERHEAD = _HEADER.size + _CRC.size
MAX_DATAGRAM = 1472
MAX_USEFUL_OCTETS = MAX_DATAGRAM - FRAME_OVERHEAD


def _u64(value: int, label: str) -> None:
    if type(value) is not int or not 0 <= value < 2**64:
        raise ValueError(f"{label} must be an unsigned 64-bit integer")


@dataclass(frozen=True)
class PilotFrame:
    stream_id: int
    sequence: int
    payload: bytes

    def __post_init__(self) -> None:
        _u64(self.stream_id, "stream ID")
        _u64(self.sequence, "sequence")
        if type(self.payload) is not bytes or not 1 <= len(self.payload) <= MAX_USEFUL_OCTETS:
            raise ValueError("useful payload length is outside the pilot frame limits")

    def encode(self) -> bytes:
        covered = _HEADER.pack(_TAG, self.stream_id, self.sequence) + self.payload
        return covered + _CRC.pack(zlib.crc32(covered))


@dataclass(frozen=True)
class FrameObservation:
    sequence: int
    useful_octets: int
    integrity_ok: bool


def inspect_frame(data: bytes, *, stream_id: int) -> FrameObservation:
    """Reject malformed or foreign records; retain bad-checksum records as invalid."""
    _u64(stream_id, "stream ID")
    if type(data) is not bytes or not FRAME_OVERHEAD < len(data) <= MAX_DATAGRAM:
        raise ValueError("invalid framed datagram length")
    tag, observed_stream, sequence = _HEADER.unpack_from(data)
    if tag != _TAG or observed_stream != stream_id:
        raise ValueError("datagram does not match the declared frame version and stream")
    covered, trailer = data[: -_CRC.size], data[-_CRC.size :]
    return FrameObservation(
        sequence,
        len(data) - FRAME_OVERHEAD,
        zlib.crc32(covered) == _CRC.unpack(trailer)[0],
    )
