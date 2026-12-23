import csv
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

from oma import pilot_local_independent as local
from oma.pilot_deadline import TimeBounds
from oma.pilot_frame_io import iter_raw_receipts
from oma.pilot_offer_schedule import AttemptTime, OfferSchedule, audit

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux-only rehearsal")


@pytest.mark.parametrize("pause_us", [0, 40000])
def test_replay_offer_roster_and_exact_local_receipts(tmp_path: Path, pause_us: int) -> None:
    dest = tmp_path / "run"
    local.run(dest, 20, 1448, 2000, 1500, pause_us)
    report = json.loads((dest / local.REPORT).read_text())
    assert report["capture_complete"] is report["service_qualified"] is False
    plan = OfferSchedule(**report["plan"])
    assert report["collector_read_loop_us"][0] >= plan.start_us + pause_us
    for direction, stream in zip(local.DIRECTIONS, local.STREAMS, strict=True):
        entry = report["directions"][direction]
        for kind in ("raw", "offers"):
            path = dest / direction / entry[kind]["name"]
            data = path.read_bytes()
            assert len(data) == entry[kind]["size_bytes"]
            assert hashlib.sha256(data).hexdigest() == entry[kind]["sha256"]
        with (dest / direction / "offer-outcomes.csv").open(newline="") as file:
            rows = list(csv.DictReader(file))
        assert [int(row["sequence"]) for row in rows] == list(range(20))
        attempts = []
        returned = set()
        for row in rows:
            seq = int(row["sequence"])
            assert int(row["due_us"]) == plan.due(seq)
            if row["outcome"] == "skipped_late":
                assert int(row["before_us"]) > plan.due(seq) + plan.tolerance_us
                assert not row["after_us"] and not row["returned_octets"]
                continue
            attempts.append(
                AttemptTime(seq, TimeBounds(int(row["before_us"]), int(row["after_us"])))
            )
            if row["outcome"] == "returned":
                returned.add(seq)
                assert int(row["returned_octets"]) == 1472
            else:
                assert row["outcome"] == "would_block"
                assert not row["returned_octets"]
        assert entry["schedule"] == asdict(audit(plan, tuple(attempts), collection_complete=True))
        assert sum(entry["outcomes"].values()) == 20
        assert entry["outcomes"]["returned"] == len(returned)
        with (dest / direction / "raw-receipts.csv").open(newline="") as file:
            receipts = list(
                iter_raw_receipts(
                    file,
                    capture=local.CAPTURE,
                    direction=direction,
                    epoch=local.EPOCH,
                    stream_id=stream,
                    max_rows=20,
                    local_duplex_payload_octets=1448,
                )
            )
        assert all(r.receipt.integrity_ok for r in receipts)
        # No assumption about scheduler or socket buffer capacity and no fixed success count.
        assert {r.receipt.seq for r in receipts} == returned
        assert len(receipts) == len(returned) == entry["writer"]["written"]


def test_fault_never_emits_completed_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(*_args: object) -> None:
        raise OSError("injected local collector fault")

    monkeypatch.setattr(local, "read_local_observation", failure)
    dest = tmp_path / "failed"
    with pytest.raises(OSError, match="injected local collector fault"):
        local.run(dest, 4, 64, 2000, 1500, 0)
    assert not (dest / local.REPORT).exists()


def test_bounds_precede_output_creation(tmp_path: Path) -> None:
    path = tmp_path / "invalid"
    with pytest.raises(ValueError):
        local.run(path, 401, 1448, 2000, 1500, 0)
    assert not path.exists()
