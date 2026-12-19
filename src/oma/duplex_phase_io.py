"""Replay exact joint-direction timing cases using synthetic normalized traces."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from oma.duplex_phase import Alignment, Event, Trace, assess


def _object(items: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for k, v in items:
        if k in result:
            raise ValueError(f"duplicate field: {k}")
        result[k] = v
    return result


def _trace(raw: object) -> Trace:
    if not isinstance(raw, dict) or raw.get("boundary") != "synthetic":
        raise ValueError("trace must declare the synthetic observation boundary")
    fields = dict(raw)
    rows = fields.pop("events")
    if not isinstance(rows, list):
        raise ValueError("events require an explicit list")
    return Trace(events=tuple(Event(**row) for row in rows), **fields)


def replay(raw: bytes) -> dict[str, object]:
    data = json.loads(raw, object_pairs_hook=_object)
    keys = {"evidence", "trace_a", "trace_b", "alignment", "width_us", "cap_bytes"}
    if not isinstance(data, dict) or set(data) != keys or data["evidence"] != "synthetic":
        raise ValueError("expected one synthetic joint-timing fixture")
    result = assess(
        _trace(data["trace_a"]),
        _trace(data["trace_b"]),
        Alignment(**data["alignment"]),
        data["width_us"],
        data["cap_bytes"],
    )
    return {"evidence": "synthetic", "sha256": sha256(raw).hexdigest(), "result": asdict(result)}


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
