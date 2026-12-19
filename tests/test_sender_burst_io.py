import pytest

from oma.sender_burst_io import replay


def test_replay_refuses_duplicate_evidence_keys():
    with pytest.raises(ValueError, match="duplicate field: evidence"):
        replay(b'{"evidence":"measured","evidence":"synthetic"}')
