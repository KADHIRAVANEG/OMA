import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.pilot_receipt_bundle import replay_bundle

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux-only local control")


@pytest.mark.parametrize(("case", "available"), [("exact", True), ("wrong-size", False)])
def test_local_sender_and_receiver_workflow(tmp_path: Path, case: str, available: bool) -> None:
    destination = tmp_path / case
    result = subprocess.run(
        [sys.executable, "-m", "oma.pilot_local_offer", str(destination), "--case", case],
        capture_output=True,
        check=True,
        text=True,
    )
    parsed = json.loads(result.stdout)
    assert parsed["sender_ranges_available"] is available
    assert parsed["service_qualified"] is False
    assert parsed["writer"]["written"] == 2
    assert parsed["offer"]["accepted_at_application"] == (2 if available else 1)
    replay = replay_bundle(destination)
    assert replay.csv.splitlines()[2].endswith(",101,4,pass" if available else ",101,5,pass")

    attempted = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.sender_offer_io",
            str(destination / "sender-attempts.csv"),
            "--capture",
            f"local-offer-{case}",
            "--direction",
            "forward",
            "--stream-id",
            "17",
            "--first-seq",
            "100",
            "--end-seq",
            "102",
            "--useful-octets",
            "4",
            "--sender-csv",
        ],
        capture_output=True,
        check=False,
        text=True,
    )
    if available:
        assert attempted.returncode == 0
        assert attempted.stdout.splitlines()[-1] == "100,102"
    else:
        assert attempted.returncode == 2
        assert not attempted.stdout
        assert "not fully accounted" in attempted.stderr
