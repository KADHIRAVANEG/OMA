import pytest

from oma.pilot_datagram_io import replay


@pytest.mark.parametrize(
    "schema,evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_strict_synthetic_document(schema: object, evidence: str) -> None:
    with pytest.raises(ValueError, match="integer|synthetic"):
        replay(
            dict(
                schema=schema,
                evidence=evidence,
                profile=None,
                sent=[],
                messages=[],
                collection_complete=False,
            )
        )
