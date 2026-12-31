"""Reference checks do not close hardware acceptance gates."""

import csv
import runpy
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(ROOT / "tools/audit_traceability.py"))["audit"]


def test_current_traceability_references_exist():
    result = audit(ROOT)
    assert not result["missing_references"]
    assert result["requirements"] == 23
    # This list means no referenced evidence, not the set of open physical gates.
    assert set(result["unresolved_evidence"]) == {
        "A-01",
        "A-08",
        "A-10",
        "A-12",
        "A-14",
        "A-15",
        "B-01",
        "B-02",
        "B-03",
    }


def _fixture(tmp_path):
    matrix = tmp_path / "docs/verification/requirements-traceability.csv"
    matrix.parent.mkdir(parents=True)
    source = ROOT / matrix.relative_to(tmp_path)
    with source.open(newline="") as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames
        rows = list(reader)
    assert columns
    for row in rows:
        for column in ("specification", "design_element", "actual_evidence"):
            for n in row[column].split(";"):
                n = n.strip()
                if n != "Not available":
                    target = tmp_path / n
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / n, target)

    def save():
        with matrix.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    save()
    return matrix, rows, save


def test_missing_reference_is_detected(tmp_path):
    matrix, rows, save = _fixture(tmp_path)
    assert matrix.is_file()
    assert not audit(tmp_path)["missing_references"]
    rows[0]["design_element"] = "missing.md;missing.json"
    save()
    result = audit(tmp_path)
    assert len(result["missing_references"]) == 2
    assert "A-01" in result["unresolved_evidence"]


def test_traceability_refuses_missing_or_duplicate_requirements(tmp_path):
    _, rows, save = _fixture(tmp_path)
    assert audit(tmp_path)["requirements"] == 23
    first = rows.pop(0)
    save()
    with pytest.raises(ValueError, match="roster mismatch.*A-01"):
        audit(tmp_path)
    rows.append(first)
    rows.append(first)
    save()
    with pytest.raises(ValueError, match="Duplicate traceability requirement: A-01"):
        audit(tmp_path)
    rows.clear()
    save()
    with pytest.raises(ValueError, match="roster mismatch"):
        audit(tmp_path)


@pytest.mark.parametrize(
    ("column", "value", "match"),
    [
        ("actual_evidence", "", "Incomplete"),
        ("design_element", "Not available", "Ambiguous unavailable"),
        ("actual_evidence", "Not available;docs/verification/erc.json", "Ambiguous unavailable"),
        ("actual_evidence", "docs/verification/erc.json;", "Empty or duplicate"),
        ("actual_evidence", "../external", "outside repository"),
        ("specification", "docs/verification/hardware-checks.md", "Wrong specification"),
    ],
)
def test_traceability_refuses_ambiguous_reference(tmp_path, column, value, match):
    _, rows, save = _fixture(tmp_path)
    rows[0][column] = value
    save()
    with pytest.raises(ValueError, match=match):
        audit(tmp_path)


def test_traceability_refuses_missing_source_or_ambiguous_header(tmp_path):
    matrix, _, _ = _fixture(tmp_path)
    content = matrix.read_text()
    matrix.write_text(content.replace("completion_limit", "actual_evidence", 1))
    with pytest.raises(ValueError, match="Unexpected traceability columns"):
        audit(tmp_path)
    matrix.write_text(content)
    spec = tmp_path / "docs/requirements/hardware-requirements.md"
    spec.unlink()
    with pytest.raises(FileNotFoundError):
        audit(tmp_path)
