import pytest

from oma.duplex_phase_io import replay


def test_duplicate_and_unlabeled_synthetic_inputs_are_rejected():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b"{}")
