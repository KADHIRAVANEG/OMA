from dataclasses import replace

import pytest

from oma.pilot_datagram import Profile, Receive, incomplete

PROFILE = Profile("capture1", "socket1", "flow1", "ab", "on", 8)
ROW = Receive("r1", PROFILE, 160, 160, False, False, 64)


def test_declare_socket_mode_and_received_byte_evidence() -> None:
    with pytest.raises(ValueError, match="identified"):
        replace(PROFILE, socket="")
    with pytest.raises(ValueError, match="stride"):
        replace(ROW, stride_bytes=0)
    with pytest.raises(ValueError, match="integer"):
        replace(ROW, copied_bytes=True)
    with pytest.raises(ValueError, match="boolean"):
        replace(ROW, control_truncated=0)  # type: ignore[arg-type]


def test_plausible_short_tail_is_not_complete_payload() -> None:
    assert incomplete(ROW) is None
    assert incomplete(replace(ROW, copied_bytes=96)) == "incomplete_payload"
    assert (
        incomplete(replace(ROW, reported_bytes=96, copied_bytes=96, payload_truncated=True))
        == "incomplete_payload"
    )
    assert incomplete(replace(ROW, control_truncated=True)) == "incomplete_control"
    assert incomplete(replace(ROW, control_truncated=None)) == "missing_truncation_evidence"
    assert (
        incomplete(replace(ROW, profile=replace(PROFILE, gro="off"))) == "inconsistent_socket_mode"
    )
    assert (
        incomplete(replace(ROW, profile=replace(PROFILE, gro="unknown"))) == "unknown_socket_mode"
    )
