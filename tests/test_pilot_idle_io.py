import pytest

from oma.pilot_idle_io import replay


@pytest.mark.parametrize(
    "schema,evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_replay_requires_synthetic_schema(schema: object, evidence: str) -> None:
    with pytest.raises(ValueError, match="integer|synthetic"):
        replay(dict(schema=schema, evidence=evidence, window=None, links=[], workload=None))
