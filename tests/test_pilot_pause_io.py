import json
import subprocess
import sys

import pytest

from oma.pilot_pause_io import replay


def test_unrecognized_output_cannot_silently_become_zero():
    row = {
        "port": "a",
        "peer": "b",
        "direction": "tx",
        "epoch": "e",
        "continuous": True,
        "evidence": "synthetic",
        "snapshots": [{"time_us": [0, 0], "count": "0"}],
    }
    with pytest.raises(ValueError, match="integer or null"):
        replay({"trial": "test", "accepted_us": [1, 2], "transmitter": row, "receiver": {}})


def test_fixture_outer_delta_and_inside_increment_are_different_claims():
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.pilot_pause_io",
            "docs/research/fixtures/pilot-pause-synthetic.json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(proc.stdout)
    assert result["transmit"] == {
        "port": "left/uplink",
        "lower": 1,
        "upper": 1,
        "status": "observed_in_window",
    }
    assert result["receive"] == {
        "port": "right/uplink",
        "lower": 0,
        "upper": 1,
        "status": "unresolved",
    }
    assert "total" not in result
