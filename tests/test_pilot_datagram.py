from dataclasses import replace

import pytest

from oma.pilot_datagram import Profile, Receive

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
