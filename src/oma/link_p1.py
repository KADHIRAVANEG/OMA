"""OMA Link P1: finite, experimental, offline record-delivery reference."""

from dataclasses import dataclass
from typing import Literal

from oma.link_fcs_reference import append_fcs32, valid_fcs32
from oma.link_incremental_marker import IncrementalMarkerScanner, MarkerTail

MAX_PAYLOAD = 64
MAX_RECORDS = 256
HEADER_OCTETS = 12
FCS_OCTETS = 4
MAX_DECODED = HEADER_OCTETS + MAX_PAYLOAD + FCS_OCTETS
MAX_ENCODED = MAX_DECODED + 1

ReceiptKind = Literal[
    "empty",
    "oversized",
    "cobs",
    "decoded_length",
    "fcs",
    "length",
    "version_type",
    "session",
    "sequence",
    "oracle_mismatch",
    "unique",
    "unique_reordered",
    "duplicate",
]


@dataclass(frozen=True)
class Receipt:
    kind: ReceiptKind
    sequence: int | None = None


@dataclass(frozen=True)
class Observation:
    declared: int
    unique: int
    reordered_unique: int
    missing: int
    tail: MarkerTail


def _check_epoch(epoch: int) -> None:
    if type(epoch) is not int or not 1 <= epoch <= 0xFFFFFFFF:
        raise ValueError("epoch must be a nonzero uint32")


def _check_payload(payload: bytes) -> None:
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_PAYLOAD:
        raise ValueError("payload must be immutable bytes, 1..64 octets")


def _encode_cobs(body: bytes) -> bytes:
    # All P1 decoded bodies are shorter than a full 254-octet COBS block.
    return b"".join(bytes([len(run) + 1]) + run for run in body.split(b"\x00"))


def _decode_cobs(encoded: bytes) -> bytes:
    """Decode one bounded canonical candidate, rejecting invalid code spans."""
    if not 1 <= len(encoded) <= MAX_ENCODED or 0 in encoded:
        raise ValueError("invalid encoded candidate")
    body = bytearray()
    i = 0
    while i < len(encoded):
        code = encoded[i]
        end = i + code
        if end > len(encoded):
            raise ValueError("code runs beyond candidate")
        body.extend(encoded[i + 1 : end])
        if end < len(encoded):
            body.append(0)
        i = end
    result = bytes(body)
    if _encode_cobs(result) != encoded:
        raise ValueError("noncanonical COBS candidate")
    return result


def encode_record(epoch: int, sequence: int, payload: bytes) -> bytes:
    """Encode the specified P1 DATA record, including both zero markers."""
    _check_epoch(epoch)
    if type(sequence) is not int or not 0 <= sequence < MAX_RECORDS:
        raise ValueError("sequence must be 0..255")
    _check_payload(payload)
    header = (
        b"\x01\x01"
        + len(payload).to_bytes(2, "big")
        + epoch.to_bytes(4, "big")
        + sequence.to_bytes(4, "big")
    )
    return b"\x00" + _encode_cobs(append_fcs32(header + payload)) + b"\x00"


class P1Receiver:
    """One finite observation; no traffic source, retry or transport side effect.

    The private tuple fixes the independently declared expectations. At most
    256 roster slots and 81 pending encoded octets are retained. Receipt events
    are returned immediately (the caller must consume them). No unbounded
    seen-ID set, event history or duplicate/error counter is retained.
    """

    def __init__(self, epoch: int, expected: tuple[bytes, ...] | list[bytes]) -> None:
        _check_epoch(epoch)
        if type(expected) not in (tuple, list) or not 1 <= len(expected) <= MAX_RECORDS:
            raise ValueError("expected roster must have 1..256 records")
        snapshot = tuple(expected)
        if not 1 <= len(snapshot) <= MAX_RECORDS:
            raise ValueError("invalid roster length")
        for payload in snapshot:
            _check_payload(payload)
        self._epoch = epoch
        self._expected = snapshot
        self._scanner = IncrementalMarkerScanner(marker=0, encoded_cap=MAX_ENCODED)
        self._seen = 0
        self._highest = -1
        self._reordered = 0
        self._finished = False

    def push_octet(self, octet: int) -> Receipt | None:
        if self._finished:
            raise RuntimeError("observation ended; construct a new receiver")
        event = self._scanner.push_octet(octet)
        if event is None:
            return None
        if event.kind == "empty":
            return Receipt("empty")
        if event.kind == "oversized":
            return Receipt("oversized")
        try:
            body = _decode_cobs(event.candidate)
        except ValueError:
            return Receipt("cobs")
        if not HEADER_OCTETS + FCS_OCTETS + 1 <= len(body) <= MAX_DECODED:
            return Receipt("decoded_length")
        if not valid_fcs32(body):
            return Receipt("fcs")
        length = int.from_bytes(body[2:4], "big")
        payload = body[HEADER_OCTETS:-FCS_OCTETS]
        if length != len(payload):
            return Receipt("length")
        if body[:2] != b"\x01\x01":
            return Receipt("version_type")
        if int.from_bytes(body[4:8], "big") != self._epoch:
            return Receipt("session")
        sequence = int.from_bytes(body[8:12], "big")
        if sequence >= len(self._expected):
            return Receipt("sequence")
        if payload != self._expected[sequence]:
            return Receipt("oracle_mismatch")
        bit = 1 << sequence
        if self._seen & bit:
            return Receipt("duplicate", sequence)
        self._seen |= bit
        if sequence < self._highest:
            self._reordered += 1
            return Receipt("unique_reordered", sequence)
        self._highest = sequence
        return Receipt("unique", sequence)

    def finish(self) -> Observation:
        """End exactly once; open tail never becomes a delivered record."""
        if self._finished:
            raise RuntimeError("observation already ended")
        self._finished = True
        tail = self._scanner.end_observation()
        unique = self._seen.bit_count()
        return Observation(
            len(self._expected), unique, self._reordered, len(self._expected) - unique, tail
        )
