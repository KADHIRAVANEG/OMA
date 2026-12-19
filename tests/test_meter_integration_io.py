import pytest

from oma.meter_integration_io import replay


def test_synthetic_replay_never_accepts_duplicate_evidence_keys():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
