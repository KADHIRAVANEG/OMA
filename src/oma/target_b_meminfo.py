"""Isolated IPv4 loopback comparison of two observation times of one kernel counter."""

import argparse
import json
import platform
import socket
import struct
import sys
from dataclasses import asdict, dataclass
from time import monotonic_ns

from oma import target_b_rxq

# The inspected Linux v6.12 UAPI layout includes nine native uint32 words.
_MEMINFO = struct.Struct("=9I")
_DROP = 8
PAYLOAD_OCTETS = 1448
MARKER = b"OMA-MEMINFO-END"


def meminfo_option() -> int:
    if sys.platform != "linux":
        raise ValueError("SO_MEMINFO control requires Linux")
    value = getattr(socket, "SO_MEMINFO", None)
    if type(value) is int:
        return value
    if platform.machine() in ("x86_64", "aarch64") and sys.maxsize > 2**32:
        return 55
    raise ValueError("SO_MEMINFO unavailable on this Python/architecture")


def decode_meminfo(raw: bytes) -> int:
    if type(raw) is not bytes or len(raw) != _MEMINFO.size:
        raise ValueError("expected exact checked nine-word SO_MEMINFO layout")
    return int(_MEMINFO.unpack(raw)[_DROP])


@dataclass(frozen=True)
class Snapshot:
    before_ns: int
    after_ns: int
    raw_hex: str
    drops: int


def _snapshot(receiver: socket.socket, kind: int) -> Snapshot:
    before = monotonic_ns()
    raw = receiver.getsockopt(socket.SOL_SOCKET, kind, _MEMINFO.size + 4)
    after = monotonic_ns()
    return Snapshot(before, after, raw.hex(), decode_meminfo(raw))


def _payload(index: int) -> bytes:
    return index.to_bytes(4, "big") + bytes(PAYLOAD_OCTETS - 4)


def _recv(receiver: socket.socket, sender: socket.socket, kind: int) -> tuple[bytes, int | None]:
    data, control, flags, peer = receiver.recvmsg(1472, socket.CMSG_SPACE(4))
    if flags or (peer is not None and peer != sender.getsockname()):
        raise ValueError("unexpected or incomplete loopback observation")
    raw = target_b_rxq._counter_bytes(control, kind)
    return data, None if raw is None else int.from_bytes(raw, sys.byteorder)


def run(count: int) -> dict[str, object]:
    """No callers can select remote addresses, arbitrary rates or a physical NIC."""
    if type(count) is not int or count not in (1, 100):
        raise ValueError("select one no-burst or 100-offer paused-reader control")
    mem_kind, rxq_kind = meminfo_option(), target_b_rxq.option()
    with (
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender,
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver,
    ):
        for sock in (sender, receiver):
            sock.bind(("127.0.0.1", 0))
        sender.connect(receiver.getsockname())
        receiver.connect(sender.getsockname())
        receiver.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8192)
        receiver.setsockopt(socket.SOL_SOCKET, rxq_kind, 1)
        receiver_buffer = receiver.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
        before = _snapshot(receiver, mem_kind)
        # No receiver read before the burst completes. This is a bounded
        # observation-time control, not the previous fixed-rate experiment.
        for seq in range(count):
            if sender.send(_payload(seq)) != PAYLOAD_OCTETS:
                raise ValueError("incomplete local send")
        burst = _snapshot(receiver, mem_kind)
        receiver.setblocking(False)
        reads: list[dict[str, int | None]] = []
        seen: set[int] = set()
        while True:
            try:
                data, captured = _recv(receiver, sender, rxq_kind)
            except BlockingIOError:
                break
            seq = int.from_bytes(data[:4], "big")
            if seq >= count or seq in seen or data != _payload(seq):
                raise ValueError("unexpected queued payload")
            seen.add(seq)
            reads.append({"sequence": seq, "ancillary_drops": captured})
        drain = _snapshot(receiver, mem_kind)
        if sender.send(MARKER) != len(MARKER):
            raise ValueError("incomplete local marker send")
        receiver.settimeout(1)
        data, marker = _recv(receiver, sender, rxq_kind)
        if data != MARKER:
            raise ValueError("expected exact post-drain marker")
        final = _snapshot(receiver, mem_kind)
    missing = count - len(seen)
    # A new socket starts with no drops; compare observed values, never
    # manufacture a counter from absent ancillary bytes.
    stable = before.drops == 0 and burst.drops == drain.drops == final.drops
    marker_matches = marker is not None and marker == final.drops
    return {
        "classification": "local_same_socket_counter_timing_only",
        "platform": platform.system(),
        "release": platform.release(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "byteorder": sys.byteorder,
        "offered_and_returned": count,
        "payload_octets": PAYLOAD_OCTETS,
        "requested_receive_buffer": 8192,
        "reported_receive_buffer": receiver_buffer,
        "baseline": asdict(before),
        "after_burst": asdict(burst),
        "queued_reads": reads,
        "after_drain": asdict(drain),
        "marker_hex": data.hex(),
        "marker_ancillary_drops": marker,
        "after_marker": asdict(final),
        "returned_without_exact_receipt": missing,
        "stable_zero_baseline_and_post_burst_count": stable,
        "present_marker_matches_live_count": marker_matches,
        "live_drop_delta_matches_missing": stable and final.drops == missing,
        "capture_complete": False,
        "service_qualified": False,
        "physical_validation": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, choices=(1, 100), required=True)
    args = parser.parse_args()
    try:
        result = run(args.count)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
