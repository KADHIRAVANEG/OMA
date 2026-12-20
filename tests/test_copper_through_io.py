import pytest

from oma.copper_through_io import replay


@pytest.mark.parametrize(
    "schema,kind",
    [
        (True, "synthetic_equal_ref_single_ended"),
        (2, "synthetic_equal_ref_single_ended"),
        (1, "measured"),
        (1, "mixed_mode"),
    ],
)
def test_replay_rejects_other_encodings(schema: object, kind: str) -> None:
    with pytest.raises(ValueError, match="integer|synthetic"):
        replay(
            dict(
                schema=schema,
                kind=kind,
                evidence=None,
                expectation=None,
                map=None,
                samples=[],
                expected=[],
            )
        )
