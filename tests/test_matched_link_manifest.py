import hashlib
import json
from pathlib import Path

import pytest

from oma.matched_link import run
from oma.matched_link_manifest import SOURCE_FILES, manifest

FIXTURE = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"


def test_manifest_digests_exact_bytes_and_omits_absolute_paths():
    config_bytes = FIXTURE.read_bytes()
    replay = run(json.loads(config_bytes))
    report_bytes = json.dumps(replay).encode()
    result = manifest(config_bytes, report_bytes)
    assert result["case_count"] == 20
    assert result["classification"] == "hypothetical_sensitivity"
    assert result["config_sha256"] == hashlib.sha256(config_bytes).hexdigest()
    assert result["report_sha256"] == hashlib.sha256(report_bytes).hexdigest()
    independent_source_hashes = {
        name: hashlib.sha256((FIXTURE.parents[1] / "src/oma" / name).read_bytes()).hexdigest()
        for name in SOURCE_FILES
    }
    assert result["package_source_sha256"] == independent_source_hashes
    assert str(FIXTURE.parent) not in json.dumps(result)
    assert manifest(config_bytes, report_bytes) == result
    assert manifest(config_bytes, report_bytes + b"\n")["report_sha256"] != result["report_sha256"]


def test_manifest_refuses_to_fingerprint_an_inconsistent_pair():
    config_bytes = FIXTURE.read_bytes()
    with pytest.raises(ValueError, match="report differs"):
        manifest(config_bytes, b"{}")
