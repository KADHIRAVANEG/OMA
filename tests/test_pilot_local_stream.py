import hashlib
import json
import sys
from pathlib import Path

import pytest

from oma import pilot_local_stream
from oma.pilot_frame_io import iter_raw_receipts
from oma.receiver_evidence import SequenceSpan
from oma.sender_offer import audit_sender_offer
from oma.sender_offer_io import read_attempts

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux-only local acquisition")


def test_spooled_files_replay_against_independent_plan(tmp_path: Path) -> None:
    dest = tmp_path / "run"
    result = pilot_local_stream.run(dest, 5, 1448)
    report = json.loads((dest / pilot_local_stream.REPORT).read_text())
    assert report["capture_complete"] is report["service_qualified"] is False
    assert result["planned_count_per_direction"] == 5
    for direction, stream in (("forward", 17), ("reverse", 18)):
        path = dest / direction / "raw-receipts.csv"
        assert report["directions"][direction]["raw"]["size_bytes"] == path.stat().st_size
        assert (
            report["directions"][direction]["raw"]["sha256"]
            == hashlib.sha256(path.read_bytes()).hexdigest()
        )
        with path.open(newline="") as f:
            rows = list(
                iter_raw_receipts(
                    f,
                    capture="local-stream",
                    direction=direction,
                    epoch="local-monotonic",
                    stream_id=stream,
                    max_rows=5,
                    local_duplex_payload_octets=1448,
                )
            )
        assert [r.receipt.seq for r in rows] == list(range(5))
        assert all(r.receipt.integrity_ok for r in rows)
        with (dest / direction / "sender-attempts.csv").open(newline="") as f:
            attempts = read_attempts(
                f, capture="local-stream", direction=direction, stream_id=stream
            )
        assert audit_sender_offer(SequenceSpan(0, 5), 1448, attempts).accepted_at_application == 5


def test_receive_failure_leaves_no_completed_run_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_args: object) -> None:
        raise OSError("injected read failure")

    monkeypatch.setattr(pilot_local_stream, "read_local_observation", fail)
    dest = tmp_path / "failed"
    with pytest.raises(OSError, match="injected read failure"):
        pilot_local_stream.run(dest, 2, 4)
    assert (dest / "forward" / "raw-receipts.csv").exists()
    assert not (dest / pilot_local_stream.REPORT).exists()


def test_invalid_count_creates_no_files(tmp_path: Path) -> None:
    dest = tmp_path / "invalid"
    with pytest.raises(ValueError):
        pilot_local_stream.run(dest, 16385, 4)
    assert not dest.exists()
