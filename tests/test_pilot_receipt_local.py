import socket
import sys

import pytest

from oma.pilot_frame import MAX_USEFUL_OCTETS, PilotFrame
from oma.pilot_receipt_local import _boundary, read_local_observation

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="local Linux recvmsg shakedown")


def test_kernel_truncation_rejects_a_plausible_full_frame_prefix() -> None:
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    with left, right:
        right.setblocking(False)
        frame = PilotFrame(7, 100, b"x" * MAX_USEFUL_OCTETS).encode()
        left.send(frame)
        left.send(frame + b"x")
        intact = read_local_observation(right)
        clipped = read_local_observation(right)
        assert intact.data == clipped.data == frame
        assert (intact.boundary, clipped.boundary) == ("one_datagram", "truncated")
        assert intact.time.lo <= intact.time.hi
        assert clipped.time.lo <= clipped.time.hi
        with pytest.raises(BlockingIOError):
            read_local_observation(right)


def test_blocking_and_stream_endpoints_are_not_admitted() -> None:
    for kind, blocking in [(socket.SOCK_DGRAM, True), (socket.SOCK_STREAM, False)]:
        left, right = socket.socketpair(socket.AF_UNIX, kind)
        with left, right:
            right.setblocking(blocking)
            with pytest.raises(ValueError, match="anonymous nonblocking Unix datagram"):
                read_local_observation(right)


def test_control_truncation_and_unknown_flags_do_not_qualify_a_boundary() -> None:
    assert _boundary(socket.MSG_CTRUNC, socket.MSG_TRUNC) == "unresolved"
    assert _boundary(1 << 30, socket.MSG_TRUNC) == "unresolved"
    assert _boundary(socket.MSG_CTRUNC | socket.MSG_TRUNC, socket.MSG_TRUNC) == "truncated"
