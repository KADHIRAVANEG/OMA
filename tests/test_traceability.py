"""Reference checks do not close hardware acceptance gates."""

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(ROOT / "tools/audit_traceability.py"))["audit"]


def test_current_traceability_references_exist():
    result = audit(ROOT)
    assert not result["missing_references"]
    assert result["unresolved_evidence"]


def test_missing_reference_is_detected(tmp_path):
    matrix = tmp_path / "docs/verification/requirements-traceability.csv"
    matrix.parent.mkdir(parents=True)
    matrix.write_text(
        "requirement_id,specification,design_element,actual_evidence\n"
        "A-01,missing.md,missing.json,Not available\n"
    )
    result = audit(tmp_path)
    assert len(result["missing_references"]) == 2
    assert result["unresolved_evidence"] == ["A-01"]
