"""Incremental known-delimiter candidate control, not a complete receiver."""

from dataclasses import dataclass
from typing import Literal

EventKind = Literal["candidate", "empty", "oversized"]
TailKind = Literal["unsynchronized", "between_markers", "pending", "discarding"]


@dataclass(frozen=True)
class MarkerEvent:
    kind: EventKind
    candidate: bytes = b""


@dataclass(frozen=True)
class MarkerTail:
    kind: TailKind
    pending_octets: int


class IncrementalMarkerScanner:
    """Finite observation over octets with bounded retained candidate data.

    A caller feeds each actual octet and consumes events immediately; no
    chunk boundary or absence of input creates a marker. An oversized
    candidate is discarded through the next marker, without retaining its
    exact total length or an output history. This bounds logical candidate
    bytes, not Python allocation overhead, elapsed time or caller queues.
    """

    def __init__(self, *, marker: int, encoded_cap: int) -> None:
        if type(marker) is not int or not 0 <= marker <= 255:
            raise ValueError("marker must be an octet")
        if type(encoded_cap) is not int or encoded_cap <= 0:
            raise ValueError("encoded cap must be a positive integer")
        self._marker = marker
        self._cap = encoded_cap
        self._synchronized = False
        self._oversized = False
        self._pending = bytearray()

    @property
    def tail(self) -> MarkerTail:
        if not self._synchronized:
            return MarkerTail("unsynchronized", 0)
        if self._oversized:
            return MarkerTail("discarding", 0)
        if self._pending:
            return MarkerTail("pending", len(self._pending))
        return MarkerTail("between_markers", 0)

    def push_octet(self, octet: int) -> MarkerEvent | None:
        """Consume exactly one octet and emit at most one closed event."""
        if type(octet) is not int or not 0 <= octet <= 255:
            raise ValueError("input must be an octet")
        if octet == self._marker:
            if not self._synchronized:
                self._synchronized = True
                return None
            if self._oversized:
                event = MarkerEvent("oversized")
            elif self._pending:
                event = MarkerEvent("candidate", bytes(self._pending))
            else:
                event = MarkerEvent("empty")
            self._pending.clear()
            self._oversized = False
            return event

        if self._synchronized and not self._oversized:
            if len(self._pending) == self._cap:
                self._pending.clear()
                self._oversized = True
            else:
                self._pending.append(octet)
        return None

    def end_observation(self) -> MarkerTail:
        """Return open-tail status and reset; never emit a closed candidate."""
        result = self.tail
        self._pending.clear()
        self._oversized = False
        self._synchronized = False
        return result
