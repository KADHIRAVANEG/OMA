import socket
import struct
import sys

import pytest

from oma import target_b_meminfo as meminfo


def test_decode_live_drop_slot_not_other_memory_fields() -> None:
    assert meminfo.decode_meminfo(struct.pack("=9I", 8, 7, 6, 5, 4, 3, 2, 1, 93)) == 93
    assert meminfo.decode_meminfo(struct.pack("=9I", *([0] * 8 + [2**32 - 1]))) == 2**32 - 1
    for bad in (b"", bytes(32), bytes(35), bytes(37), bytes(40)):
        with pytest.raises(ValueError, match="exact checked nine-word"):
            meminfo.decode_meminfo(bad)


@pytest.mark.parametrize("machine", ["x86_64", "aarch64"])
def test_known_linux_abi_fallback(monkeypatch, machine: str) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(sys, "maxsize", (1 << 63) - 1)
    monkeypatch.delattr(socket, "SO_MEMINFO", raising=False)
    monkeypatch.setattr(meminfo.platform, "machine", lambda: machine)
    assert meminfo.meminfo_option() == 55


def test_unsupported_platform_and_missing_abi_refused(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delattr(socket, "SO_MEMINFO", raising=False)
    monkeypatch.setattr(meminfo.platform, "machine", lambda: "mips64")
    with pytest.raises(ValueError, match="unavailable"):
        meminfo.meminfo_option()
    monkeypatch.setattr(socket, "SO_MEMINFO", 91, raising=False)
    assert meminfo.meminfo_option() == 91
    monkeypatch.setattr(sys, "platform", "darwin")
    with pytest.raises(ValueError, match="requires Linux"):
        meminfo.meminfo_option()


@pytest.mark.parametrize("invalid", [0, 2, True, 101])
def test_only_bounded_loopback_controls(invalid: int) -> None:
    with pytest.raises(ValueError, match="select one"):
        meminfo.run(invalid)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux private loopback")
@pytest.mark.parametrize("count", [1, 100])
def test_live_observation_times_and_absence(count: int) -> None:
    try:
        result = meminfo.run(count)
    except (OSError, ValueError) as exc:
        # Only unsupported kernel/runtime options or incompatible layout may skip.
        if isinstance(exc, OSError) and exc.errno in (92, 95):
            pytest.skip(str(exc))
        if isinstance(exc, ValueError) and (
            "unavailable" in str(exc) or "exact checked nine-word" in str(exc)
        ):
            pytest.skip(str(exc))
        raise
    assert result["physical_validation"] is result["service_qualified"] is False
    assert result["offered_and_returned"] == count
    assert len(result["queued_reads"]) + result["returned_without_exact_receipt"] == count
    assert result["marker_hex"] == meminfo.MARKER.hex()
    stamps = [result[key] for key in ("baseline", "after_burst", "after_drain", "after_marker")]
    assert all(
        first["before_ns"] <= first["after_ns"] <= second["before_ns"]
        for first, second in zip(stamps, stamps[1:], strict=False)
    )
    assert stamps[0]["drops"] == 0
    assert all(
        meminfo.decode_meminfo(bytes.fromhex(stamp["raw_hex"])) == stamp["drops"]
        for stamp in stamps
    )
    if count == 1:
        assert result["returned_without_exact_receipt"] == 0
        assert result["marker_ancillary_drops"] is None
    if result["marker_ancillary_drops"] is None:
        assert result["present_marker_matches_live_count"] is False
    # Reconciliation is diagnostic; don't assert a fixed capacity or exact
    # number of dropped records on a different live host.
    if result["stable_zero_baseline_and_post_burst_count"]:
        assert result["live_drop_delta_matches_missing"] is (
            stamps[-1]["drops"] == result["returned_without_exact_receipt"]
        )
