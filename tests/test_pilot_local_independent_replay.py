import hashlib
import json
import sys
from pathlib import Path

import pytest

from oma.pilot_local_independent import REPORT, run
from oma.pilot_local_independent_replay import _offers, replay
from oma.pilot_offer_schedule import OfferSchedule

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux local acquisition")


def test_reconcile_fresh_files_and_refuse_report_plan_change(tmp_path: Path) -> None:
    dest = tmp_path / "fresh"
    run(dest, 12, 64, 2000, 1500, 24000)
    result = replay(dest, 12, 64, 2000, 1500, 24000)
    assert result["capture_complete"] is result["service_qualified"] is False
    with pytest.raises(ValueError, match="scope"):
        replay(dest, 12, 64, 2000, 1500, 0)
    with pytest.raises(ValueError, match="relative plan"):
        replay(dest, 13, 64, 2000, 1500, 24000)
    offers = dest / "forward" / "offer-outcomes.csv"
    data = offers.read_bytes()
    offers.write_bytes(data + b"\n")
    with pytest.raises(ValueError, match="manifest mismatch"):
        replay(dest, 12, 64, 2000, 1500, 24000)


def test_rehashed_truncated_roster_still_refused(tmp_path: Path) -> None:
    dest = tmp_path / "incomplete"
    run(dest, 12, 64, 2000, 1500, 0)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    offers = dest / "reverse" / "offer-outcomes.csv"
    lines = offers.read_bytes().splitlines(keepends=True)
    data = b"".join(lines[:-1])
    offers.write_bytes(data)
    record = report["directions"]["reverse"]["offers"]
    record.update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="incomplete offer roster"):
        replay(dest, 12, 64, 2000, 1500, 0)


def test_incorrect_decision_cannot_be_relabelled_as_attempt() -> None:
    plan = OfferSchedule(0, 2000, 1000, 500)
    header = "sequence,due_us,before_us,after_us,outcome,returned_octets\n"
    assert _offers(header + "0,0,501,,skipped_late,\n1,1000,1100,1102,would_block,\n", plan, 64)[
        0
    ] == {"returned": 0, "would_block": 1, "skipped_late": 1}
    with pytest.raises(ValueError, match="decision policy"):
        _offers(header + "0,0,501,502,would_block,\n1,1000,1100,1102,would_block,\n", plan, 64)


@pytest.mark.parametrize("pause_us", [0, 100_000])
def test_ipv4_return_and_retention_are_separate(tmp_path: Path, pause_us: int) -> None:
    dest = tmp_path / "ipv4"
    run(dest, 50, 1448, 2000, 1500, pause_us, ipv4_loopback=True)
    result = replay(dest, 50, 1448, 2000, 1500, pause_us, ipv4_loopback=True)
    assert result["classification"] == "reconciled_ipv4_loopback_files_only"
    assert result["capture_complete"] is result["service_qualified"] is False
    for direction in ("forward", "reverse"):
        entry = result["directions"][direction]
        assert sum(entry["outcomes"].values()) == 50
        assert (
            entry["exact_retained"] + entry["returned_without_exact_receipt"]
            == entry["outcomes"]["returned"]
        )
        assert entry["exact_retained_useful_bits"] == entry["exact_retained"] * 1448 * 8
    with pytest.raises(ValueError, match="scope"):
        replay(dest, 50, 1448, 2000, 1500, pause_us)


def test_ipv4_missing_rows_are_not_promoted_to_delivery(tmp_path: Path) -> None:
    dest = tmp_path / "ipv4"
    run(dest, 12, 64, 4000, 3500, 0, ipv4_loopback=True)
    before = replay(dest, 12, 64, 4000, 3500, 0, ipv4_loopback=True)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    # An empty retained file is consistent with a missing acquisition history.
    # A locally recomputed digest cannot prove capture completeness or delivery.
    raw_path = dest / "forward" / "raw-receipts.csv"
    header = raw_path.read_bytes().splitlines(keepends=True)[0]
    raw_path.write_bytes(header)
    entry = report["directions"]["forward"]
    entry["raw"].update(size_bytes=len(header), sha256=hashlib.sha256(header).hexdigest())
    entry["writer"].update(observed=0, written=0)
    report_path.write_text(json.dumps(report))
    after = replay(dest, 12, 64, 4000, 3500, 0, ipv4_loopback=True)
    assert after["directions"]["forward"]["exact_retained"] == 0
    assert (
        after["directions"]["forward"]["returned_without_exact_receipt"]
        == before["directions"]["forward"]["outcomes"]["returned"]
    )
    assert after["capture_complete"] is after["service_qualified"] is False


def test_ipv4_replay_rejects_unreconciled_writer(tmp_path: Path) -> None:
    dest = tmp_path / "ipv4"
    run(dest, 4, 64, 4000, 3500, 0, ipv4_loopback=True)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    report["directions"]["forward"]["writer"]["truncated"] += 1
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="writer report"):
        replay(dest, 4, 64, 4000, 3500, 0, ipv4_loopback=True)
