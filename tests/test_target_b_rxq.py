import json
import socket
import sys
from pathlib import Path

import pytest

from oma import target_b_rxq as rxq
from oma.pilot_local_independent import REPORT, run
from oma.pilot_local_independent_replay import replay

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux queue telemetry")


def _witness(counter_hex: str | None) -> dict[str, object]:
    return {
        "marker_hex": rxq.marker("forward").hex(),
        "read_lo_us": 100,
        "read_hi_us": 101,
        "counter_hex": counter_hex,
        "byteorder": "little",
    }


@pytest.mark.parametrize("machine", ["x86_64", "aarch64"])
def test_known_linux_socket_abi_without_python_constant(monkeypatch, machine) -> None:
    monkeypatch.delattr(socket, "SO_RXQ_OVFL", raising=False)
    monkeypatch.setattr(rxq.platform, "machine", lambda: machine)
    monkeypatch.setattr(sys, "maxsize", (1 << 63) - 1)
    assert rxq.option() == 40


@pytest.mark.parametrize(
    "machine,maxsize",
    [("aarch64", (1 << 31) - 1), ("armv7l", (1 << 31) - 1), ("mips64", (1 << 63) - 1)],
)
def test_missing_python_constant_does_not_guess_unknown_abi(monkeypatch, machine, maxsize) -> None:
    monkeypatch.delattr(socket, "SO_RXQ_OVFL", raising=False)
    monkeypatch.setattr(rxq.platform, "machine", lambda: machine)
    monkeypatch.setattr(sys, "maxsize", maxsize)
    with pytest.raises(ValueError, match="unavailable on this Python/architecture"):
        rxq.option()


def test_python_constant_preferred_and_nonlinux_still_refused(monkeypatch) -> None:
    monkeypatch.setattr(socket, "SO_RXQ_OVFL", 99, raising=False)
    monkeypatch.setattr(rxq.platform, "machine", lambda: "unknown")
    assert rxq.option() == 99
    monkeypatch.setattr(sys, "platform", "darwin")
    with pytest.raises(ValueError, match="requires Linux"):
        rxq.option()


def test_counter_absence_and_exact_uint32_reconciliation() -> None:
    assert rxq.reconcile(_witness(None), "forward", 100, 9) == {
        "socket_drop_counter": None,
        "missing_not_accounted_by_socket_counter": None,
    }
    assert rxq.reconcile(_witness("07000000"), "forward", 100, 9) == {
        "socket_drop_counter": 7,
        "missing_not_accounted_by_socket_counter": 2,
    }
    with pytest.raises(ValueError, match="exceeds"):
        rxq.reconcile(_witness("0a000000"), "forward", 100, 9)
    for malformed in ("00 00 00", "0000000G", "000000", "FFFFFFFF"):
        with pytest.raises(ValueError):
            rxq.reconcile(_witness(malformed), "forward", 100, 9)
    with pytest.raises(ValueError, match="scope or read interval"):
        rxq.reconcile(_witness(None), "reverse", 100, 9)
    with pytest.raises(ValueError, match="scope or read interval"):
        rxq.reconcile(_witness(None), "forward", 101, 9)


def test_ancillary_rejects_duplicate_wrong_kind_and_truncated() -> None:
    kind = 40
    control = (socket.SOL_SOCKET, kind, b"\x07\0\0\0")
    assert rxq._counter_bytes([], kind) is None
    assert rxq._counter_bytes([control], kind) == control[2]
    for invalid in (
        [control, control],
        [(socket.SOL_SOCKET, kind + 1, control[2])],
        [(socket.SOL_SOCKET, kind, b"\x07")],
    ):
        with pytest.raises(ValueError, match="unexpected receive-queue ancillary"):
            rxq._counter_bytes(invalid, kind)


def test_live_paused_receiver_and_out_of_window_probe(tmp_path: Path) -> None:
    try:
        rxq.option()
    except ValueError as exc:
        pytest.skip(str(exc))
    dest = tmp_path / "probe"
    args = (dest, 100, 1448, 2000, 1500, 200000)
    run(*args, ipv4_loopback=True, rxq_overflow=True)
    result = replay(*args, ipv4_loopback=True, rxq_overflow=True)
    for direction in ("forward", "reverse"):
        entry = result["directions"][direction]
        missing = entry["returned_without_exact_receipt"]
        assert entry["outcomes"]["returned"] == missing + entry["exact_retained"]
        if (counter := entry["socket_drop_counter"]) is not None:
            assert 0 <= counter <= missing
            assert entry["missing_not_accounted_by_socket_counter"] == missing - counter
        else:
            assert entry["missing_not_accounted_by_socket_counter"] is None
    assert result["capture_complete"] is result["service_qualified"] is False
    with pytest.raises(ValueError, match="mode"):
        replay(*args, ipv4_loopback=True)
    report = json.loads((dest / REPORT).read_text())
    forward = report["directions"]["forward"]["rxq_probe"]
    reverse = report["directions"]["reverse"]["rxq_probe"]
    original_forward = forward.copy()
    original_reverse = reverse.copy()
    # Correct marker bytes/counters and valid individual post-window
    # bounds, but an impossible inter-direction chronology.
    forward["read_lo_us"] = reverse["read_hi_us"] + 100
    forward["read_hi_us"] = forward["read_lo_us"] + 1
    (dest / REPORT).write_text(json.dumps(report))
    with pytest.raises(ValueError, match="queue probe chronology"):
        replay(*args, ipv4_loopback=True, rxq_overflow=True)
    # Place both invented reads strictly after the original probes.
    # A two-microsecond overlap is impossible, one may be rounding.
    anchor = original_reverse["read_hi_us"] + 100
    forward.update(read_lo_us=anchor, read_hi_us=anchor + 5)
    reverse.update(read_lo_us=anchor + 3, read_hi_us=anchor + 7)
    (dest / REPORT).write_text(json.dumps(report))
    with pytest.raises(ValueError, match="queue probe chronology"):
        replay(*args, ipv4_loopback=True, rxq_overflow=True)
    reverse["read_lo_us"] = anchor + 4
    (dest / REPORT).write_text(json.dumps(report))
    assert replay(*args, ipv4_loopback=True, rxq_overflow=True) == result
    forward.update(original_forward)
    reverse.update(original_reverse)
    forward["marker_hex"] = rxq.marker("reverse").hex()
    (dest / REPORT).write_text(json.dumps(report))
    with pytest.raises(ValueError, match="scope or read interval"):
        replay(*args, ipv4_loopback=True, rxq_overflow=True)


def test_probe_requires_explicit_ipv4(tmp_path: Path) -> None:
    dest = tmp_path / "invalid"
    with pytest.raises(ValueError, match="requires explicit IPv4"):
        run(dest, 10, 64, 2000, 1500, 0, rxq_overflow=True)
    assert not dest.exists()
