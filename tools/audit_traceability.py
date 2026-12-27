"""Audit requirement evidence references; never infer physical validation.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

import csv
import json
import re
from pathlib import Path

COLUMNS = (
    "requirement_id",
    "specification",
    "design_element",
    "verification_method",
    "expected_result",
    "actual_evidence",
    "highest_partial_status",
    "completion_limit",
)
GATE_IDS = {"GATE-ERC", "GATE-DRC", "GATE-CAD", "GATE-HDL", "GATE-FW"}
SPECIFICATION = "docs/requirements/hardware-requirements.md"


def _expected_ids(root: Path) -> set[str]:
    # The published requirements table, not the matrix being audited, owns
    # the A/B roster. Require the documented table and unique IDs.
    spec = (root / SPECIFICATION).read_text(encoding="utf-8")
    ids = re.findall(r"(?m)^\|\s*([AB]-[0-9]{2})\s*\|", spec)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Missing or duplicate IDs in hardware requirements table")
    if not any(i.startswith("A-") for i in ids) or not any(i.startswith("B-") for i in ids):
        raise ValueError("Both hardware research targets must be represented")
    return set(ids) | GATE_IDS


def audit(root: Path) -> dict[str, object]:
    """Report missing references and explicitly unresolved evidence rows."""
    root = root.resolve()
    expected = _expected_ids(root)
    matrix = root / "docs/verification/requirements-traceability.csv"
    missing = []
    unresolved = []
    seen: set[str] = set()
    with matrix.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, strict=True)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected traceability columns")
        rows = list(reader)
    for row in rows:
        if None in row or any(not isinstance(row[c], str) or not row[c].strip() for c in COLUMNS):
            raise ValueError("Incomplete or overlong traceability row")
        rid = row["requirement_id"]
        if rid in seen:
            raise ValueError(f"Duplicate traceability requirement: {rid}")
        seen.add(rid)
        if rid in expected - GATE_IDS and row["specification"] != SPECIFICATION:
            raise ValueError(f"Wrong specification reference for {rid}")
        for column in ("specification", "design_element", "actual_evidence"):
            names = [name.strip() for name in row[column].split(";")]
            if not all(names) or len(names) != len(set(names)):
                raise ValueError(f"Empty or duplicate reference: {rid}.{column}")
            if "Not available" in names:
                if column != "actual_evidence" or names != ["Not available"]:
                    raise ValueError(f"Ambiguous unavailable evidence: {rid}.{column}")
                unresolved.append(rid)
                continue
            for name in names:
                reference = Path(name)
                target = (root / reference).resolve()
                if (
                    reference.is_absolute()
                    or ".." in reference.parts
                    or not target.is_relative_to(root)
                ):
                    raise ValueError(f"Reference outside repository: {rid}.{column}")
                if not target.is_file():
                    missing.append({"requirement": rid, "path": name})
    if seen != expected:
        absent, unexpected = sorted(expected - seen), sorted(seen - expected)
        raise ValueError(f"Traceability roster mismatch: missing={absent}; unexpected={unexpected}")
    return {
        "requirements": len(rows),
        "missing_references": missing,
        "unresolved_evidence": unresolved,
        "scope": "Reference integrity only; no manufacturing or hardware validation approval",
    }


if __name__ == "__main__":
    result = audit(Path(__file__).resolve().parents[1])
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result["missing_references"]))
