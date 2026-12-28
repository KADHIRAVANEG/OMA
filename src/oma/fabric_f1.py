"""OMA Fabric F1: bounded offline application records, not a network transport."""

from collections.abc import Callable
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final, Literal

VERSION = 1
REQUEST: Final = 1
RESULT: Final = 2
HEADER_OCTETS = 10
MAX_PENDING = 75
MAX_ROSTER = 256
Kind = Literal[1, 2]
Terminal = Literal["invalid_header", "truncated", "ended", "delivery_failed"]
Receipt = Literal["unique", "duplicate", "unexpected_id", "oracle_mismatch"]


@dataclass(frozen=True)
class Record:
    kind: Kind
    selector: int
    correlation: int
    payload: bytes

    def __post_init__(self) -> None:
        if type(self.kind) is not int or self.kind not in (REQUEST, RESULT):
            raise ValueError("invalid kind")
        if type(self.selector) is not int or not 0 <= self.selector <= 0xFFFF:
            raise ValueError("selector must be uint16")
        if type(self.correlation) is not int or not 0 <= self.correlation <= 0xFFFFFFFF:
            raise ValueError("correlation must be uint32")
        low, high = (1, 64) if self.kind == REQUEST else (2, 65)
        if type(self.payload) is not bytes or not low <= len(self.payload) <= high:
            raise ValueError("invalid payload length or type")


def encode(record: Record) -> bytes:
    return (
        bytes((VERSION, record.kind))
        + record.selector.to_bytes(2, "big")
        + record.correlation.to_bytes(4, "big")
        + len(record.payload).to_bytes(2, "big")
        + record.payload
    )


class StreamDecoder:
    """One direction of a finite ordered abstract stream.

    Synchronous callback delivery avoids accumulating past records. A bad
    successor cannot erase a completed predecessor. No recovery after invalid
    header; the caller must explicitly end a stream to detect truncation.
    """

    _kind: Kind
    _pending: bytearray
    _target: int
    _feeding: bool

    def __init__(self, kind: Kind) -> None:
        if type(kind) is not int or kind not in (REQUEST, RESULT):
            raise ValueError("invalid direction")
        self._kind = kind
        self._pending = bytearray()
        self._target = HEADER_OCTETS
        self._terminal: Terminal | None = None
        self._feeding = False

    @property
    def terminal(self) -> Terminal | None:
        return self._terminal

    @property
    def pending_octets(self) -> int:
        return len(self._pending)

    def feed(self, chunk: bytes, deliver: Callable[[Record], None]) -> None:
        if self._terminal is not None or self._feeding:
            raise RuntimeError("terminal or reentrant stream")
        if type(chunk) is not bytes:
            raise ValueError("chunk must be immutable bytes")
        self._feeding = True
        try:
            pos = 0
            while pos < len(chunk):
                take = min(self._target - len(self._pending), len(chunk) - pos)
                self._pending.extend(chunk[pos : pos + take])
                pos += take
                if len(self._pending) != self._target:
                    continue
                if self._target == HEADER_OCTETS:
                    length = int.from_bytes(self._pending[8:10], "big")
                    low, high = (1, 64) if self._kind == REQUEST else (2, 65)
                    if (
                        self._pending[0] != VERSION
                        or self._pending[1] != self._kind
                        or not low <= length <= high
                    ):
                        self._terminal = "invalid_header"
                        self._pending.clear()
                        return
                    self._target = HEADER_OCTETS + length
                else:
                    record = Record(
                        self._kind,
                        int.from_bytes(self._pending[2:4], "big"),
                        int.from_bytes(self._pending[4:8], "big"),
                        bytes(self._pending[10:]),
                    )
                    self._pending.clear()
                    self._target = HEADER_OCTETS
                    deliver(record)
        except BaseException:
            # A failed callback invalidates this observation; do not resume
            # as though the undispatched remaining bytes had been consumed.
            self._terminal = "delivery_failed"
            self._pending.clear()
            raise
        finally:
            self._feeding = False

    def end(self) -> Terminal:
        if self._feeding:
            raise RuntimeError("cannot end during delivery")
        if self._terminal is None:
            self._terminal = "truncated" if self._pending else "ended"
            self._pending.clear()
        return self._terminal


def _handler(tag: int, request: Record) -> Record:
    if request.kind != REQUEST:
        raise ValueError("dispatch expects a request")
    return Record(RESULT, request.selector, request.correlation, bytes((tag,)) + request.payload)


def _a(request: Record) -> Record:
    return _handler(0xA1, request)


def _b(request: Record) -> Record:
    return _handler(0xB2, request)


# Both arms use precisely the same deterministic read-only handlers.
_ROUTES = MappingProxyType({0x0102: _a, 0x0304: _b})


def direct(request: Record) -> Record | None:
    if request.kind != REQUEST:
        raise ValueError("dispatch expects a request")
    if request.selector == 0x0102:
        return _a(request)
    if request.selector == 0x0304:
        return _b(request)
    return None


def mapped(request: Record) -> Record | None:
    if request.kind != REQUEST:
        raise ValueError("dispatch expects a request")
    handler = _ROUTES.get(request.selector)
    return None if handler is None else handler(request)


@dataclass(frozen=True)
class Expected:
    request: Record
    tag: int

    def __post_init__(self) -> None:
        if (
            type(self.request) is not Record
            or self.request.kind != REQUEST
            or type(self.tag) is not int
            # Acceptance domain is declared independently of the dispatch table.
            or (self.request.selector, self.tag) not in ((0x0102, 0xA1), (0x0304, 0xB2))
        ):
            raise ValueError("expected request for a declared selector/tag pair required")


class ReceiptBook:
    """Bounded independent intended roster, not inferred from arrivals/routes."""

    def __init__(self, roster: tuple[Expected, ...]) -> None:
        if type(roster) is not tuple or not 1 <= len(roster) <= MAX_ROSTER:
            raise ValueError("expected immutable 1..256 roster")
        if any(type(entry) is not Expected for entry in roster):
            raise ValueError("roster entries must be validated Expected records")
        by_id = {entry.request.correlation: entry for entry in roster}
        if len(by_id) != len(roster):
            raise ValueError("duplicate correlation in roster")
        self._roster = MappingProxyType(by_id)
        self._seen: set[int] = set()

    @property
    def declared(self) -> int:
        return len(self._roster)

    @property
    def unique(self) -> int:
        return len(self._seen)

    @property
    def missing(self) -> int:
        return self.declared - self.unique

    def observe(self, result: Record) -> Receipt:
        if type(result) is not Record:
            raise ValueError("receipt must be a validated Record")
        expected = self._roster.get(result.correlation)
        if expected is None:
            return "unexpected_id"
        if (
            result.kind != RESULT
            or result.selector != expected.request.selector
            or result.payload != bytes((expected.tag,)) + expected.request.payload
        ):
            return "oracle_mismatch"
        if result.correlation in self._seen:
            return "duplicate"
        self._seen.add(result.correlation)
        return "unique"
