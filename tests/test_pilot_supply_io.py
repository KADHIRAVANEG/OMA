import pytest

from oma.pilot_supply_io import replay


@pytest.mark.parametrize("kind, version", [("synthetic", True), ("measured", 1), ("synthetic", 2)])
def test_replay_header_rejects_non_synthetic_records(kind: str, version: object) -> None:
    with pytest.raises(ValueError, match="synthetic schema 1"):
        replay(
            dict(
                schema=version,
                evidence=kind,
                order="ABBA",
                captures=[],
                legs=[],
                voltage_limit_mv=0,
                frequency_limit_mhz=0,
                affine=None,
            )
        )
