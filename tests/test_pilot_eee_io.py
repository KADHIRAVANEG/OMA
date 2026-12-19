import pytest

from oma.pilot_eee_io import replay


def test_replay_does_not_allow_conflicting_evidence_labels():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b'{"evidence":"bench","left":{},"right":{},"max_bracket_us":2}')
