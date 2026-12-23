import sys
from pathlib import Path

import pytest

from oma.pilot_local_duplex import replay, run
from oma.pilot_receipt_bundle import replay_bundle

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux-only local rehearsal")


def test_local_duplex_exact(tmp_path: Path) -> None:
    dest = tmp_path / "exact"
    result = run(dest, 16, 1448, "exact")
    assert result["local_both_match"] is True
    assert result["service_qualified"] is False
    assert replay(dest, 16, 1448, "exact") == result
    for name in ("forward", "reverse"):
        bundle = replay_bundle(dest / name)
        assert bundle.writer.written == 16
        assert all(row.endswith(",1448,pass") for row in bundle.csv.splitlines()[1:])


def test_crc_valid_same_size_payload_fault(tmp_path: Path) -> None:
    dest = tmp_path / "fault"
    result = run(dest, 8, 64, "reverse-payload-fault")
    assert result["local_both_match"] is False
    assert result["service_qualified"] is False
    assert replay(dest, 8, 64, "reverse-payload-fault") == result
    for name in ("forward", "reverse"):
        bundle = replay_bundle(dest / name)
        assert bundle.writer.written == 8
        assert all(row.endswith(",64,pass") for row in bundle.csv.splitlines()[1:])
    assert result["directions"]["forward"]["exact_unique_records"] == 8
    assert result["directions"]["reverse"]["exact_unique_records"] == 7
    assert result["directions"]["reverse"]["sender"]["accepted_at_application"] == 8


@pytest.mark.parametrize(("count", "size"), [(0, 1), (4097, 1), (1, 0), (1, 1449)])
def test_preflight_rejects_out_of_bounds(tmp_path: Path, count: int, size: int) -> None:
    dest = tmp_path / "invalid"
    with pytest.raises(ValueError):
        run(dest, count, size, "exact")
    assert not dest.exists()


def test_replay_rejects_modified_raw_file(tmp_path: Path) -> None:
    dest = tmp_path / "exact"
    run(dest, 2, 4, "exact")
    path = dest / "reverse" / "raw-receipts.csv"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="raw bytes"):
        replay(dest, 2, 4, "exact")
