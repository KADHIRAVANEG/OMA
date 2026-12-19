"""Replay the sender burst adjudicator on an explicitly synthetic fixture."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from oma.sender_burst import Cap, Capture, Departure, assess, assess_pair


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def _capture(value: object) -> Capture:
    if not isinstance(value, dict) or value.get("boundary") != "synthetic":
        raise ValueError("each capture must have synthetic boundary")
    fields = dict(value)
    rows = fields.pop("events")
    if not isinstance(rows, list):
        raise ValueError("events must be a list")
    return Capture(events=tuple(Departure(**row) for row in rows), **fields)


def replay(raw: bytes) -> dict[str, object]:
    data = json.loads(raw, object_pairs_hook=_unique)
    fields = {"evidence", "cap", "left", "right"}
    if not isinstance(data, dict) or set(data) != fields or data["evidence"] != "synthetic":
        raise ValueError("expected synthetic fixture with cap, left and right")
    cap = Cap(**data["cap"])
    left, right = _capture(data["left"]), _capture(data["right"])
    return {
        "evidence": "synthetic",
        "sha256": sha256(raw).hexdigest(),
        "left": asdict(assess(left, cap)),
        "right": asdict(assess(right, cap)),
        "pair": asdict(assess_pair(left, right, cap)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.fixture.read_bytes())
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
