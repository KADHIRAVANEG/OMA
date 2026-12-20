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
