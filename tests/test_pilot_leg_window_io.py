import json
import subprocess
import sys

import pytest

from oma.pilot_leg_window_io import replay


def test_bounds_replay_refuses_unbracketed_point_metadata():
    payload = {
        "scope": "bench",
        "epoch": "one",
        "block": "a",
        "block_us": [0, 22],
        "reference_us": [0, 10],
        "candidate_us": [12, 22],
        "gap_us": 2,
        "captures": ["ref", "cand"],
        "witnesses": [{"capture": "cand", "epoch": "one", "received_at_us": 12}],
    }
    with pytest.raises(ValueError, match="start_us end_us"):
        replay(payload)


def test_invented_midpoints_pass_while_the_full_bounds_do_not():
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.pilot_leg_window_io",
            "docs/research/fixtures/pilot-leg-window-synthetic.json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    assert out["kind"] == "timing_only"
    assert out["overall"] == "unresolved"
    assert out["gap_us"] == {"lower": 1800, "upper": 2600}
    assert out["reference"] == out["candidate"] == out["separation"] == "unresolved"
