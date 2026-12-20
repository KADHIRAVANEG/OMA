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
