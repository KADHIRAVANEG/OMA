"""Read an offline capture budget JSON; do not inspect or write to capture disks."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from oma.pilot_storage import CapacityPool, CaptureFile, screen_capture_storage


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate input key: {key}")
        result[key] = value
    return result


def _rows(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("pools and files must be arrays of objects")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("budget", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.budget.read_text(encoding="utf-8"), object_pairs_hook=_object)
        if not isinstance(data, dict) or set(data) != {"pools", "files"}:
            raise ValueError("input requires exactly pools and files")
        pools = tuple(CapacityPool(**row) for row in _rows(data["pools"]))
        files = tuple(CaptureFile(**row) for row in _rows(data["files"]))
        results = screen_capture_storage(pools, files)
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "classification": "planning_only",
                "pools": [asdict(row) for row in results],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
