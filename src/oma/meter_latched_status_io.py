"""Replay a synthetic meter read ledger without sending any instrument commands."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from oma.meter_coverage import MeterInterval
from oma.meter_latched_status import IssuedRead, Witness, assess, target_event_excluded


def _unique(items: list[tuple[str, object]]) -> dict[str, object]:
    seen: dict[str, object] = {}
    for key, value in items:
        if key in seen:
            raise ValueError(f"duplicate field: {key}")
        seen[key] = value
    return seen


def replay(raw: bytes) -> dict[str, object]:
    obj = json.loads(raw, object_pairs_hook=_unique)
    fields = {"evidence", "window", "witness", "issued_reads"}
    if not isinstance(obj, dict) or set(obj) != fields or obj["evidence"] != "synthetic":
        raise ValueError("expected synthetic window, witness and issued reads")
    if not isinstance(obj["issued_reads"], list):
        raise ValueError("issued_reads must be an explicit list")
    result = assess(
        MeterInterval(*obj["window"]),
        tuple(IssuedRead(**row) for row in obj["issued_reads"]),
        Witness(**obj["witness"]),
    )
    return {
        "evidence": "synthetic",
        "sha256": sha256(raw).hexdigest(),
        "assessment": asdict(result),
        "target_event_excluded": target_event_excluded(result),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        report = replay(args.fixture.read_bytes())
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
