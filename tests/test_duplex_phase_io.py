import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.duplex_phase_io import replay


def test_duplicate_and_unlabeled_synthetic_inputs_are_rejected():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b"{}")


def test_equal_marginal_peaks_mask_joint_load_contrast():
    path = Path("docs/research/fixtures/duplex-phase-synthetic.json")
    staggered = json.loads(
        subprocess.check_output([sys.executable, "-m", "oma.duplex_phase_io", str(path)], text=True)
    )["result"]
    assert staggered["marginal_peaks"] == [512, 512]
    assert staggered["joint_peak_bounds"] == [512, 512]
    assert staggered["status"] == "within_cap"
    data = json.loads(path.read_bytes())
    for event in data["trace_b"]["events"]:
        event["time_us"] -= 500
    aligned = replay(json.dumps(data).encode())["result"]
    assert aligned["marginal_peaks"] == (512, 512)
    assert aligned["joint_peak_bounds"] == (1024, 1024)
    assert aligned["status"] == "above_cap"
