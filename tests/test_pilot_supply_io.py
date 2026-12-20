import json
import subprocess
import sys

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


def test_fixture_reports_as_run_and_conditional_bounds_separately() -> None:
    out = subprocess.run(
        [sys.executable, "-m", "oma.pilot_supply_io", "docs/research/pilot-supply-synthetic.json"],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(out.stdout)
    assert data["time_shift_us"] == [0, 1]
    assert data["as_run_uw"] == [[40000, 1], [40000, 1]]
    assert data["voltage_mean_mv"] == {"status": "different", "difference": [[4000, 1], [4000, 1]]}
    assert data["voltage_only_what_if_uw"] == [[-40000, 1], [120000, 1]]
