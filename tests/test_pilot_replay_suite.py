import json
import subprocess
import sys
from fractions import Fraction

import pytest

import oma.pilot_replay_suite as suite


@pytest.mark.parametrize("bad", ['{"a":1,"a":2}', '{"a":NaN}', '{"a":Infinity}', '{"a":1e999}'])
def test_fixture_json_rejects_ambiguous_data(tmp_path, bad):
    path = tmp_path / "case.json"
    path.write_text(bad, encoding="utf-8")
    with pytest.raises(ValueError):
        suite.load_json(path)


def test_schema_names_and_claims_are_explicit():
    case = {"name": "case-a", "replay": "example", "fixture": "a.json", "claims": {"x": None}}
    manifest = {"schema": 1, "kind": "synthetic", "cases": [case]}
    assert suite.parse_manifest(manifest)[0].claims == {"x": None}
    with pytest.raises(ValueError, match="duplicate case"):
        suite.parse_manifest({**manifest, "cases": [case, case]})
    with pytest.raises(ValueError, match="synthetic"):
        suite.parse_manifest({**manifest, "kind": "hardware"})
    with pytest.raises(ValueError, match="claims"):
        suite.parse_manifest({**manifest, "cases": [{**case, "claims": {}}]})


def test_fixture_resolution_rejects_paths_and_outside_symlinks(tmp_path):
    fixture = tmp_path / "fixtures"
    fixture.mkdir()
    assert suite.fixture_path(fixture, "synthetic-a.json") == fixture / "synthetic-a.json"
    for outside in ("../a.json", "/a.json", "nested/a.json"):
        with pytest.raises(ValueError, match="basename"):
            suite.fixture_path(fixture, outside)
    (fixture / "a.json").symlink_to(tmp_path / "outside.json")
    with pytest.raises(ValueError, match="inside"):
        suite.fixture_path(fixture, "a.json")


def test_dispatch_is_limited_to_known_offline_methods():
    with pytest.raises(ValueError, match="unsupported replay"):
        suite.dispatch("python", {})


def test_claims_preserve_exact_rationals_and_missing_is_not_null():
    actual = {"power": (Fraction(2, 3), Fraction(5)), "ok": True}
    expected = {"power": [[2, 3], [5, 1]], "unknown": None, "ok": 1}
    assert suite.compare_claims(actual, expected) == ("ok", "unknown")


def test_runner_preserves_a_failed_case_and_attempts_other_cases(tmp_path):
    payload = '{"scope":"run","accepted_us":[0,2],"rows":[],"uncovered_power_uw":null}'
    (tmp_path / "empty.json").write_text(payload, encoding="utf-8")
    report = suite.run(
        (
            suite.Case("broken", "meter-aperture", "missing.json", {"full_window_pj": None}),
            suite.Case("wrong", "meter-aperture", "empty.json", {"full_window_pj": [0, 0]}),
            suite.Case("correct", "meter-aperture", "empty.json", {"full_window_pj": None}),
        ),
        tmp_path,
    )
    assert report["total"] == 3
    assert report["passed"] == 1
    assert report["reports"][1]["mismatched"] == ("full_window_pj",)


def test_cli_signals_claim_mismatch_and_keeps_output(tmp_path):
    (tmp_path / "fixtures").mkdir()
    datum = {"scope": "x", "accepted_us": [0, 1], "rows": [], "uncovered_power_uw": None}
    (tmp_path / "fixtures/case.json").write_text(json.dumps(datum), encoding="utf-8")
    case = {
        "name": "mismatch",
        "replay": "meter-aperture",
        "fixture": "case.json",
        "claims": {"full_window_pj": [0, 0]},
    }
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps({"kind": "synthetic", "schema": 1, "cases": [case]}), encoding="utf-8"
    )
    result = subprocess.run(
        [sys.executable, "-m", "oma.pilot_replay_suite", str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert json.loads(result.stdout)["reports"][0]["mismatched"] == ["full_window_pj"]


def test_published_suite_passes_and_is_byte_stable():
    command = [
        sys.executable,
        "-m",
        "oma.pilot_replay_suite",
        "docs/research/pilot-replay-suite.json",
    ]
    first = subprocess.run(command, capture_output=True, text=True, check=True)
    second = subprocess.run(command, capture_output=True, text=True, check=True)
    assert first.stdout == second.stdout
    report = json.loads(first.stdout)
    assert report["kind"] == "synthetic"
    assert report["passed"] == report["total"] == 6
    assert all(not row["mismatched"] for row in report["reports"])


def test_reconnect_requires_two_separately_confined_inputs(tmp_path):
    root = tmp_path / "fixtures"
    root.mkdir()
    plan = {
        "name": "reconnect",
        "replay": "reconnect",
        "fixture": "plan.json",
        "claims": {"screen_status": "insufficient_evidence"},
    }
    manifest = {"schema": 1, "kind": "synthetic", "cases": [plan]}
    with pytest.raises(ValueError, match="expected fields"):
        suite.parse_manifest(manifest)
    with pytest.raises(ValueError, match="separate observations"):
        suite.parse_manifest({**manifest, "cases": [{**plan, "observations": "plan.json"}]})
    case = suite.parse_manifest({**manifest, "cases": [{**plan, "observations": "../a.json"}]})[0]
    result = suite.run((case,), root)
    assert result["passed"] == 0
    assert result["reports"][0]["observations"] == "../a.json"
    assert result["reports"][0]["error"] == "ValueError"


def test_reconnect_replay_preserves_raw_plan_hash():
    import hashlib
    from pathlib import Path

    root = Path("docs/research/fixtures")
    case = suite.Case(
        "reconnect",
        "reconnect",
        "pilot-reconnect-plan-synthetic.json",
        {"screen_status": "insufficient_evidence"},
        "pilot-reconnect-observations-synthetic.json",
    )
    report = suite.dispatch_case(case, root)
    assert report["plan_sha256"] == hashlib.sha256((root / case.fixture).read_bytes()).hexdigest()
    assert case.observations is not None
    assert (
        report["observations_sha256"]
        == hashlib.sha256((root / case.observations).read_bytes()).hexdigest()
    )
    assert report["screen_status"] == "insufficient_evidence"
