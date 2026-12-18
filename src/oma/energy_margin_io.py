"""Offline practical-savings sensitivity for supplied energy interval fixtures."""

import argparse
import hashlib
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from typing import Any

from oma.capture_replay import read_object
from oma.energy_margin import (
    EnergyBounds,
    QualifiedBlock,
    block_influence,
    candidate_ratio,
    candidate_saving,
    mean_block_savings,
    practical_check,
)


def _exact(value: Any) -> Fraction:
    if type(value) is int or isinstance(value, str):
        try:
            return Fraction(value)
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError("invalid exact rational input") from error
    raise ValueError("expected integer or exact rational string")


def _energy(value: Any) -> EnergyBounds:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("energy requires two ordered bounds in pJ/useful bit")
    return EnergyBounds(_exact(value[0]), _exact(value[1]))


def analyze(raw: bytes) -> dict[str, Any]:
    row = read_object(raw)
    if row.keys() != {"schema", "minimum_ppm", "minimum_pj_per_bit", "blocks"}:
        raise ValueError("expected schema, both practical thresholds, and blocks")
    if type(row["schema"]) is not int or row["schema"] != 1:
        raise ValueError("expected schema version 1")
    if not isinstance(row["blocks"], list) or not row["blocks"]:
        raise ValueError("expected at least one block")
    blocks = []
    per_block = []
    ppm, absolute = row["minimum_ppm"], _exact(row["minimum_pj_per_bit"])
    for item in row["blocks"]:
        if not isinstance(item, dict) or item.keys() != {"id", "reference", "candidate"}:
            raise ValueError("each block needs id, reference and candidate")
        reference, candidate = _energy(item["reference"]), _energy(item["candidate"])
        block = QualifiedBlock(item["id"], reference, candidate)
        blocks.append(block)
        check = practical_check(reference, candidate, minimum_ppm=ppm, minimum_pj_per_bit=absolute)
        per_block.append(
            {
                "id": block.block_id,
                "candidate_reference_ratio": list(map(str, candidate_ratio(reference, candidate))),
                "savings_pj_per_useful_bit": list(map(str, candidate_saving(reference, candidate))),
                **asdict(check),
                "both": check.together,
            }
        )
    all_blocks = tuple(blocks)
    return {
        "schema": 1,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "evidence": "sensitivity_of_supplied_bounds_only",
        "minimum_ppm": ppm,
        "minimum_pj_per_bit": str(absolute),
        "blocks": per_block,
        "descriptive_mean_savings_pj_per_bit": list(map(str, mean_block_savings(all_blocks))),
        "leave_one_out_savings_pj_per_bit": [
            {"removed_block": key, "savings": [str(lo), str(hi)]}
            for key, lo, hi in block_influence(all_blocks)
        ]
        if len(all_blocks) >= 2
        else [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        report = analyze(args.input.read_bytes())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
