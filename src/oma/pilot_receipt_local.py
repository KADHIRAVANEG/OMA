"""Local-only receive adapter for exercising the receipt evidence path."""

import socket
import sys
from time import monotonic_ns

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import MAX_DATAGRAM
from oma.pilot_receipt_bundle import RawObservation
from oma.pilot_receipt_writer import Boundary


def _boundary(flags: int, payload_flag: int, *, has_control: bool = False) -> Boundary:
    if flags & payload_flag:
        return "truncated"
    if flags or has_control:
        return "unresolved"
    return "one_datagram"


def read_local_observation(sock: socket.socket) -> RawObservation:
    """Read from an anonymous Linux Unix-domain datagram socket pair, never IP."""
    if sys.platform != "linux":
        raise ValueError("local receipt adapter requires Linux")
    # A connected anonymous datagram endpoint cannot introduce a named or IP path.
    if (
        sock.family != socket.AF_UNIX
        or sock.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_DGRAM
        or sock.getsockname() != ""
        or sock.getpeername() != ""
        or sock.gettimeout() != 0.0
    ):
        raise ValueError("use a connected anonymous nonblocking Unix datagram socket pair")
    before_ns = monotonic_ns()
    data, control, flags, _ = sock.recvmsg(MAX_DATAGRAM, 0)
    after_ns = monotonic_ns()
    # This brackets the application read call, not packet arrival or a meter epoch.
    time = TimeBounds(before_ns // 1000, (after_ns + 999) // 1000)
    boundary = _boundary(flags, socket.MSG_TRUNC, has_control=bool(control))
    return RawObservation(time, data, boundary)
