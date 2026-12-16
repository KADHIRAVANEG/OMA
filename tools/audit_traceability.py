"""Audit requirement evidence references; never infer physical validation.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

import csv
import json
from pathlib import Path


def audit(root: Path) -> dict[str, object]:
    """Report missing artifacts and explicitly unresolved evidence rows."""
    matrix = root / "docs/verification/requirements-traceability.csv"
    missing = []
    unresolved = []
    with matrix.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for column in ("specification", "design_element", "actual_evidence"):
            for name in row[column].split(";"):
                name = name.strip()
                if name == "Not available":
                    unresolved.append(row["requirement_id"])
                elif name and not (root / name).is_file():
                    missing.append({"requirement": row["requirement_id"], "path": name})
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
