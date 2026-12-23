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
