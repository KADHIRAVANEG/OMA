"""Replay a synthetic, explicit single-ended control; not a Touchstone reader."""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from oma.copper_through import Evidence, Expectation, Expected, PortMap, Sample, check_grid
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_replay_suite import load_json


def _int(v: object) -> int:
    if type(v) is not int:
        raise ValueError("expected integer")
    return v


def _items(v: object) -> list[object]:
    if not isinstance(v, list):
        raise ValueError("expected JSON array")
    return v


def _sample(v: object) -> Sample:
    s = fields(v, "frequency_hz matrix_ppm")
    matrix = tuple(tuple(pair(z) for z in _items(row)) for row in _items(s["matrix_ppm"]))
    return Sample(_int(s["frequency_hz"]), matrix)


def _target(v: object) -> Expected:
    t = fields(v, "frequency_hz sdd21_ppm tolerance_ppm")
    return Expected(_int(t["frequency_hz"]), pair(t["sdd21_ppm"]), _int(t["tolerance_ppm"]))


def replay(v: object) -> dict[str, object]:
    x = fields(v, "schema kind evidence expectation map samples expected")
    if _int(x["schema"]) != 1 or x["kind"] != "synthetic_equal_ref_single_ended":
        raise ValueError("only schema 1 synthetic equal-reference single-ended controls")
    e = fields(x["evidence"], "export port_map_source calibration planes fixture references_mohm")
    refs = _items(e["references_mohm"])
    if len(refs) != 4:
        raise ValueError("expected four real reference impedances")
    evidence = Evidence(
        label(e["export"]),
        label(e["port_map_source"]),
        label(e["calibration"]),
        label(e["planes"]),
        label(e["fixture"]),
        (_int(refs[0]), _int(refs[1]), _int(refs[2]), _int(refs[3])),
    )
    b = fields(x["expectation"], "basis fixture planes reference_mohm")
    expectation = Expectation(
        label(b["basis"]), label(b["fixture"]), label(b["planes"]), _int(b["reference_mohm"])
    )
    p = fields(x["map"], "near far")
    mapping = PortMap(pair(p["near"]), pair(p["far"]))
    results = check_grid(
        evidence,
        expectation,
        mapping,
        tuple(_target(z) for z in _items(x["expected"])),
        tuple(_sample(z) for z in _items(x["samples"])),
    )
    return {
        "evidence": "synthetic",
        "schema": 1,
        "checked_map": asdict(mapping),
        "frequencies": [asdict(r) for r in results],
    }


def _exact(v: object) -> list[int]:
    if not isinstance(v, Fraction):
        raise TypeError("unexpected exact value")
    return [v.numerator, v.denominator]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        report = replay(load_json(args.input))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True, default=_exact))


if __name__ == "__main__":
    main()
