"""Bounded Linux IPv4 receive-queue telemetry; never a wire-loss measurement."""

import platform
import socket
import sys
from time import monotonic_ns

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import MAX_DATAGRAM
from oma.pilot_receipt_bundle import RawObservation
from oma.pilot_receipt_writer import Boundary
from oma.target_b_loopback import _validate_pair


def option() -> int:
    if sys.platform != "linux":
        raise ValueError("receive-queue probe requires Linux")
    value = getattr(socket, "SO_RXQ_OVFL", None)
    if type(value) is int:
        return value
    # Linux v6.12 asm-generic/socket.h defines 40; the ARM64 UAPI
    # inherits that mandatory header (no arch override), including the
    # Raspberry Pi rpi-6.12.y source. Restrict fallback to known ABIs.
    machine = platform.machine()
    if machine == "x86_64" or (machine == "aarch64" and sys.maxsize > 2**32):
        return 40
    raise ValueError("SO_RXQ_OVFL unavailable on this Python/architecture")


def _counter_bytes(control: list[tuple[int, int, bytes]], kind: int) -> bytes | None:
    if not control:
        return None
    if len(control) != 1 or control[0][:2] != (socket.SOL_SOCKET, kind) or len(control[0][2]) != 4:
        raise ValueError("unexpected receive-queue ancillary data")
    return control[0][2]


def read(
    receiver: socket.socket, sender: socket.socket, kind: int
) -> tuple[RawObservation, bytes | None]:
    _validate_pair(receiver, sender)
    before = monotonic_ns()
    data, control, flags, peer = receiver.recvmsg(MAX_DATAGRAM, socket.CMSG_SPACE(4))
    after = monotonic_ns()
    if peer is not None and peer != sender.getsockname():
        raise ValueError("unexpected loopback datagram peer")
    if flags & socket.MSG_CTRUNC:
        raise ValueError("receive-queue ancillary data truncated")
    counter = _counter_bytes(control, kind)
    boundary: Boundary = "one_datagram"
    if flags & socket.MSG_TRUNC:
        boundary = "truncated"
    elif flags:
        boundary = "unresolved"
    observation = RawObservation(TimeBounds(before // 1000, (after + 999) // 1000), data, boundary)
    return observation, counter


def marker(direction: str) -> bytes:
    if direction not in ("forward", "reverse"):
        raise ValueError("invalid probe direction")
    return f"OMA-RXQ-END-{direction}".encode("ascii")


def probe(
    sender: socket.socket, receiver: socket.socket, kind: int, direction: str
) -> dict[str, object]:
    expected = marker(direction)
    if sender.send(expected) != len(expected):
        raise ValueError("partial queue probe send")
    # No other offers remain. Use a bounded timeout for the out-of-window probe.
    receiver.settimeout(1)
    try:
        observation, counter = read(receiver, sender, kind)
    finally:
        receiver.setblocking(False)
    if observation.boundary != "one_datagram" or observation.data != expected:
        raise ValueError("post-drain queue probe did not return the exact marker")
    return {
        "marker_hex": observation.data.hex(),
        "read_lo_us": observation.time.lo,
        "read_hi_us": observation.time.hi,
        "counter_hex": None if counter is None else counter.hex(),
        "byteorder": sys.byteorder,
    }


def reconcile(value: object, direction: str, earliest_us: int, missing: int) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != {
        "marker_hex",
        "read_lo_us",
        "read_hi_us",
        "counter_hex",
        "byteorder",
    }:
        raise ValueError("missing or malformed queue-probe witness")
    if (
        value["marker_hex"] != marker(direction).hex()
        or type(value["read_lo_us"]) is not int
        or type(value["read_hi_us"]) is not int
        or not earliest_us <= value["read_lo_us"] <= value["read_hi_us"]
        or value["byteorder"] not in ("little", "big")
    ):
        raise ValueError("queue probe scope or read interval contradicts the run")
    raw = value["counter_hex"]
    if raw is None:
        # Absence is not a measured zero.
        counter = None
    else:
        if type(raw) is not str or len(raw) != 8:
            raise ValueError("malformed uint32 queue counter")
        decoded = bytes.fromhex(raw)
        if len(decoded) != 4 or decoded.hex() != raw:
            raise ValueError("noncanonical queue counter bytes")
        counter = int.from_bytes(decoded, value["byteorder"])
        if counter > missing:
            raise ValueError("socket drop count exceeds returned offers without exact receipts")
    return {
        "socket_drop_counter": counter,
        "missing_not_accounted_by_socket_counter": None if counter is None else missing - counter,
    }
