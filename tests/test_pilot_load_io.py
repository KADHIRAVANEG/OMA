import pytest

from oma.pilot_load_io import replay


@pytest.mark.parametrize(
    "version, evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_strict_replay_header(version: object, evidence: str) -> None:
    value = dict(
        version=version, evidence=evidence, low=None, high=None, planned=[], observed=[], limit_uw=0
    )
    with pytest.raises(ValueError, match="version 1 synthetic"):
        replay(value)
