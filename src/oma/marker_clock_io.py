"""Reproduce a causal clock-offset example from entirely synthetic timestamps."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from oma.marker_clock import ClockIdentity, EpochPlan, Exchange, Stamp, qualify


def _fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    items: dict[str, object] = {}
    for key, value in pairs:
        if key in items:
            raise ValueError(f"duplicate field: {key}")
        items[key] = value
    return items


def replay(raw: bytes) -> dict[str, object]:
    obj = json.loads(raw, object_pairs_hook=_fields)
    keys = {"evidence", "plan", "exchanges"}
    if not isinstance(obj, dict) or set(obj) != keys or obj["evidence"] != "synthetic":
        raise ValueError("expected synthetic marker evidence")
    fields = dict(obj["plan"])
    axes = ClockIdentity(**fields.pop("clock_a")), ClockIdentity(**fields.pop("clock_b"))
    plan = EpochPlan(*axes, **fields)
    rows = []
    for record in obj["exchanges"]:
        row = dict(record)
        row["clock_a"] = ClockIdentity(**row["clock_a"])
        row["clock_b"] = ClockIdentity(**row["clock_b"])
        for field in ("a", "b", "c", "d"):
            row[field] = Stamp(**row[field])
        rows.append(Exchange(**row))
    result = qualify(plan, tuple(rows))
    return {"evidence": "synthetic", "sha256": sha256(raw).hexdigest(), "bound": asdict(result)}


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
