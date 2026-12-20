"""Replay a declared load-line holdout roster without contacting bench equipment."""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_load import Observation, Setup, check_roster
from oma.pilot_replay_suite import load_json


def _observation(value: object) -> Observation:
    x = fields(value, "capture setup window_us rate_bps power_uw qualified")
    s = fields(x["setup"], "link phy pacing traffic_mix meter_scope clock_epoch")
    q = x["qualified"]
    if type(q) is not bool:
        raise ValueError("expected explicit qualified boolean")
    return Observation(
        label(x["capture"]),
        Setup(
            label(s["link"]),
            label(s["phy"]),
            label(s["pacing"]),
            label(s["traffic_mix"]),
            label(s["meter_scope"]),
            label(s["clock_epoch"]),
        ),
        Bounds(*pair(x["window_us"])),
        Bounds(*pair(x["rate_bps"])),
        Bounds(*pair(x["power_uw"])),
        q,
    )


def replay(value: object) -> dict[str, object]:
    x = fields(value, "version evidence low high planned observed limit_uw")
    if type(x["version"]) is not int or x["version"] != 1 or x["evidence"] != "synthetic":
        raise ValueError("only version 1 synthetic records are supported")
    planned, observed, limit = x["planned"], x["observed"], x["limit_uw"]
    if not isinstance(planned, list) or not isinstance(observed, list) or type(limit) is not int:
        raise ValueError("expected roster, observed records, and integer tolerance")
    results = check_roster(
        _observation(x["low"]),
        _observation(x["high"]),
        tuple(label(i) for i in planned),
        tuple(_observation(i) for i in observed),
        limit,
    )
    return {
        "evidence": "synthetic",
        "version": 1,
        "holdouts": [{"capture": i, **asdict(result)} for i, result in results.items()],
    }


def _exact(value: object) -> list[int]:
    if isinstance(value, Fraction):
        return [value.numerator, value.denominator]
    raise TypeError("unexpected replay output")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        report = replay(load_json(args.input))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True, default=_exact))


if __name__ == "__main__":
    main()
