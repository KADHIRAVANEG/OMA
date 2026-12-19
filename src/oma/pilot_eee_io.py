"""Replay the Ethernet power-setting evidence gate with synthetic observations."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from oma.pilot_eee import PortState, Run, Segment, compare


def _object(entries: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in entries:
        if key in out:
            raise ValueError(f"duplicate field: {key}")
        out[key] = value
    return out


def _run(raw: object) -> Run:
    if not isinstance(raw, dict):
        raise ValueError("run must be an object")
    fields = dict(raw)
    before, after, segments = (fields.pop(key) for key in ("before", "after", "segments"))
    if not all(isinstance(value, list) for value in (before, after, segments)):
        raise ValueError("snapshots and topology must be lists")
    return Run(
        before=tuple(PortState(**row) for row in before),
        after=tuple(PortState(**row) for row in after),
        segments=tuple(Segment(**row) for row in segments),
        **fields,
    )


def replay(raw: bytes) -> dict[str, object]:
    data = json.loads(raw, object_pairs_hook=_object)
    if (
        not isinstance(data, dict)
        or set(data) != {"evidence", "left", "right", "max_bracket_us"}
        or data["evidence"] != "synthetic"
    ):
        raise ValueError("expected two-configuration synthetic evidence")
    result = compare(_run(data["left"]), _run(data["right"]), max_bracket_us=data["max_bracket_us"])
    return {
        "evidence": "synthetic",
        "input_sha256": sha256(raw).hexdigest(),
        "screen": asdict(result),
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
