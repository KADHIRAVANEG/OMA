import json
import subprocess
import sys

import pytest

from oma.pilot_block_roster_io import parse_lineage, replay


def test_empty_outcomes_leave_the_planned_block_explicit():
    result = replay(
        {
            "scope": "lab",
            "planned": [{"id": "slot", "span_us": [0, 100]}],
            "outcomes": [],
            "envelopes": [],
        }
    )
    assert result["absent_blocks"] == ("slot",)
    assert result["roster_order"] == "unavailable"


def test_duplicate_fields_fail_without_output(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"scope":"x","scope":"y"}', encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "oma.pilot_block_roster_io", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "duplicate field: scope" in result.stderr
    assert not result.stdout


def test_fixture_exhibits_opposite_conditional_and_complete_case_orderings():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.pilot_block_roster_io",
            "docs/research/fixtures/pilot-block-roster-synthetic.json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["observed_mean_uw"] == [[-50000, 1], [-50000, 1]]
    assert payload["roster_mean_uw"] is None
    assert payload["conditional_mean_uw"] == [[10000, 1], [40000, 1]]
    assert payload["tie_threshold_uw"] == [[100000, 1], [100000, 1]]
    assert payload["observed_order"] == "candidate_lower"
    assert payload["conditional_order"] == "reference_lower"


def test_lineage_replay_does_not_infer_boundary_for_an_unlabeled_meter_row():
    with pytest.raises(ValueError, match="boundary"):
        parse_lineage(
            {
                "id": "a",
                "scope": "bench",
                "retained": {"arm": "reference", "capture": "c", "record": "m", "power_uw": [1, 2]},
                "missing": {},
            }
        )


def test_paired_meter_lineage_reproduces_the_roster_result_without_measuring_missing_leg():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.pilot_block_roster_io",
            "docs/research/fixtures/pilot-meter-leg-lineage-synthetic.json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)
    assert data["missing_meter"] == ["c"]
    assert data["measured_blocks"] == ["a", "b"]
    assert data["roster_mean_uw"] is None
    assert data["conditional_mean_uw"] == [[10000, 1], [40000, 1]]
    derived = data["lineage"][0]
    assert derived["retained_meter"]["record"] == "synthetic-reference-meter-c"
    assert derived["conditional_bound"]["source"] == "synthetic-prespecified-candidate-bound-c"
    assert derived["conditional_delta_uw"] == [130000, 220000]


def test_replay_rejects_raw_and_derived_fallback_for_same_block():
    from pathlib import Path

    fixture = Path("docs/research/fixtures/pilot-meter-leg-lineage-synthetic.json")
    data = json.loads(fixture.read_text(encoding="utf-8"))
    data["envelopes"] = [
        {"id": "c", "scope": data["scope"], "delta_uw": [0, 0], "rationale": "duplicate"}
    ]
    with pytest.raises(ValueError, match="duplicate envelope"):
        replay(data)
