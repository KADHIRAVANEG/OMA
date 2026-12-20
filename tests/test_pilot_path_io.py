import pytest

from oma.pilot_path_io import replay


@pytest.mark.parametrize(
    "version,evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_replay_only_accepts_declared_synthetic_schema(version: object, evidence: str) -> None:
    with pytest.raises(ValueError, match="synthetic schema"):
        replay(dict(schema=version, evidence=evidence, design=None, slots=[], witnesses=[]))
