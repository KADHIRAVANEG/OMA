import socket
import sys
from pathlib import Path

import pytest

from oma.target_b_loopback import replay, run

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux-only loopback")


def test_fixed_ipv4_loopback_roster_replays_without_sockets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "rehearsal"
    observed = run(dest)

    def forbidden_socket(*args: object, **kwargs: object) -> None:
        raise AssertionError("replay tried to open a socket")

    monkeypatch.setattr(socket, "socket", forbidden_socket)
    assert observed == replay(dest)
    assert not observed["capture_complete"]
    assert not observed["service_qualified"]
    controls = observed["observations"]
    for direction in ("forward", "reverse"):
        assert controls[direction]["exact_retained_records"] == 2
        assert controls[direction]["current_stream_useful_octets"] == 2896
    assert controls["stale"]["exact_retained_records"] == 1
    assert controls["stale"]["stale_stream_excluded"]
    assert controls["stale"]["current_stream_useful_octets"] == 0
    assert controls["truncated"]["truncated"] == 1
    assert controls["truncated"]["exact_retained_records"] == 0
    assert controls["truncated"]["current_stream_useful_octets"] == 0


def test_replay_rejects_tampered_old_stream_bytes(tmp_path: Path) -> None:
    dest = tmp_path / "rehearsal"
    run(dest)
    path = dest / "stale" / "raw-receipts.csv"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="raw bytes"):
        replay(dest)


def test_replay_rejects_scope_substitution(tmp_path: Path) -> None:
    import shutil

    dest = tmp_path / "rehearsal"
    run(dest)
    shutil.rmtree(dest / "reverse")
    shutil.copytree(dest / "forward", dest / "reverse")
    with pytest.raises(ValueError, match="frozen loopback roster"):
        replay(dest)
