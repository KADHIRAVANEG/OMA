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
