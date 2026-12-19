import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.sender_burst_io import replay


def test_replay_refuses_duplicate_evidence_keys():
    with pytest.raises(ValueError, match="duplicate field: evidence"):
        replay(b'{"evidence":"measured","evidence":"synthetic"}')


def test_fixture_equal_fixed_bins_but_different_caps():
    path = Path("docs/research/fixtures/sender-burst-synthetic.json")
    data = json.loads(path.read_bytes())
    for name in ("left", "right"):
        events = data[name]["events"]
        bins = [
            sum(
                e["useful_bytes"]
                for e in events
                if s <= e["earliest_us"] <= e["latest_us"] < s + 1000
            )
            for s in (0, 1000)
        ]
        assert bins == [1024, 1024]
    result = json.loads(
        subprocess.check_output([sys.executable, "-m", "oma.sender_burst_io", str(path)], text=True)
    )
    assert result["left"]["peak"] == [1024, 1280]
    assert result["right"]["peak"] == [2048, 2048]
    assert result["pair"]["status"] == "cap_violated"
