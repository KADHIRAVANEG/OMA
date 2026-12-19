"""Replay a sourced-specification illustration, never a measurement import."""

import argparse
import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from oma.optical_channel import Allowance, ChannelScope, Direction, Route
from oma.optical_window import Rail, Receiver


def _interval(value: object) -> Rail:
    if not isinstance(value, list) or len(value) != 2 or not all(isinstance(x, str) for x in value):
        raise ValueError("expected an interval of two exact rational strings")
    return Rail(Fraction(value[0]), Fraction(value[1]))


def replay(raw: bytes) -> dict[str, object]:
    case = json.loads(raw)
    if case["evidence"] != "illustrative_specification_screen":
        raise ValueError("only illustrative specification inputs are supported")
    scope = ChannelScope(**case["scope"])
    a = case["allowance"]
    if not isinstance(a["maximum_loss_db"], str):
        raise ValueError("maximum loss must be an exact rational string")
    limit = Allowance(
        scope, _interval(a["distance_m"]), Fraction(a["maximum_loss_db"]), a["source"]
    )
    launch = _interval(case["launch_dbm"])
    rx = Receiver(_interval(case["sensitivity_dbm"]), _interval(case["bright_limit_dbm"]))
    observations = []
    for record in case["routes"]:
        route = Route(
            scope,
            _interval(record["length_m"]),
            _interval(record["loss_db"]),
            record["loss_source"],
        )
        result = Direction(launch, rx, route, limit).evaluate()
        observations.append(
            {
                "id": record["id"],
                "receiver_gate": result.receiver.overall,
                "received_dbm": [
                    str(result.receiver.received_dbm.lo),
                    str(result.receiver.received_dbm.hi),
                ],
                "channel_gate": result.channel.state,
                "channel_reason": result.channel.reason,
                "channel_margin_db": None
                if result.channel.margin_db is None
                else [str(result.channel.margin_db.lo), str(result.channel.margin_db.hi)],
                "overall": result.overall,
            }
        )
    return {
        "evidence": case["evidence"],
        "input_sha256": sha256(raw).hexdigest(),
        "allowance_source": limit.source,
        "routes": observations,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.input.read_bytes())
    except (ArithmeticError, OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
