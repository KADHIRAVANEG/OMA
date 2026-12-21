import io
import json
import subprocess
import sys
from pathlib import Path

from oma.receiver_evidence import ReceiverPlan, SequenceSpan, verify_sender_ranges
from oma.receiver_evidence_io import read_sender

_HEADER = "capture,direction,stream_id,sequence,submitted_octets,outcome,returned_octets\n"


def _replay(path: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.sender_offer_io",
            str(path),
            "--capture",
            "one",
            "--direction",
            "forward",
            "--stream-id",
            "7",
            "--first-seq",
            "100",
            "--end-seq",
            "102",
            "--useful-octets",
            "4",
            *extra,
        ],
        capture_output=True,
        check=False,
        text=True,
    )


def test_exact_offer_replays_through_existing_sender_input(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text(
        _HEADER + "one,forward,7,100,28,returned,28\none,forward,7,101,28,returned,28\n"
    )
    run = _replay(path, "--sender-csv")
    assert run.returncode == 0, run.stderr
    verify_sender_ranges(
        ReceiverPlan(SequenceSpan(100, 102), 4), read_sender(io.StringIO(run.stdout))
    )
    report = json.loads(_replay(path).stdout)
    assert report["service_qualified"] is False


def test_failed_offer_withholds_csv_and_keeps_the_reason(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text(_HEADER + "one,forward,7,100,28,returned,28\none,forward,7,101,28,error,\n")
    run = _replay(path, "--sender-csv")
    assert run.returncode == 2 and not run.stdout
    assert "not fully accounted" in run.stderr
    assert json.loads(_replay(path).stdout)["offer"]["send_errors"] == [101]


def test_another_stream_is_rejected_before_export(tmp_path: Path) -> None:
    path = tmp_path / "ledger.csv"
    path.write_text(_HEADER + "one,forward,8,100,28,returned,28\n")
    run = _replay(path)
    assert run.returncode == 2 and not run.stdout
    assert "independent sender scope" in run.stderr
