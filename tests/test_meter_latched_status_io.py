import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.meter_latched_status_io import replay


def test_partial_or_non_synthetic_records_are_not_accepted_by_cli_replay():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b'{"evidence":"bench","window":[0,2],"witness":{},"issued_reads":[]}')


def test_lost_reply_fixture_keeps_status_unknown_despite_final_raw_zero():
    path = Path("docs/research/fixtures/meter-latched-status-synthetic.json")
    found = json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "oma.meter_latched_status_io", str(path)], text=True
        )
    )
    assert found["assessment"]["definite_in_window"] == ["mid-flag"]
    assert found["target_event_excluded"] is False
    data = json.loads(path.read_bytes())
    data["issued_reads"][2]["raw"] = None
    lost = replay(json.dumps(data).encode())
    assert lost["assessment"]["status"] == "unknown"
    assert lost["target_event_excluded"] is None
