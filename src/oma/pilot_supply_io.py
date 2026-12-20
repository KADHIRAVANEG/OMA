"""Replay synthetic AC supply evidence without connecting to a meter."""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from typing import Literal

from oma.meter_aperture import Bounds
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_replay_suite import load_json
from oma.pilot_supply import (
    AffineBound,
    Block,
    Leg,
    SupplyPlane,
    affine_what_if,
    contrast,
    mean_screen,
    midpoint_shift_us,
    worst_pair_screen,
)


def _plane(v: object) -> SupplyPlane:
    s = fields(v, "source input_id epoch mode")
    return SupplyPlane(
        label(s["source"]), label(s["input_id"]), label(s["epoch"]), label(s["mode"])
    )


def _maybe(v: object) -> Bounds | None:
    return None if v is None else Bounds(*pair(v))


def _leg(v: object) -> Leg:
    x = fields(
        v,
        "capture plane power_window_us power_uw supply_window_us "
        "supply_evidence mean_rms_mv mean_freq_mhz",
    )
    witness = x["supply_evidence"]
    return Leg(
        label(x["capture"]),
        _plane(x["plane"]),
        Bounds(*pair(x["power_window_us"])),
        Bounds(*pair(x["power_uw"])),
        _maybe(x["supply_window_us"]),
        None if witness is None else label(witness),
        _maybe(x["mean_rms_mv"]),
        _maybe(x["mean_freq_mhz"]),
    )


def replay(v: object) -> dict[str, object]:
    x = fields(v, "schema evidence order captures legs voltage_limit_mv frequency_limit_mhz affine")
    if type(x["schema"]) is not int or x["schema"] != 1 or x["evidence"] != "synthetic":
        raise ValueError("only synthetic schema 1 is supported")
    order, c, legs = x["order"], x["captures"], x["legs"]
    vm, fm = x["voltage_limit_mv"], x["frequency_limit_mhz"]
    if (
        order not in ("ABBA", "BAAB")
        or not isinstance(c, list)
        or len(c) != 4
        or not isinstance(legs, list)
        or len(legs) != 4
        or type(vm) is not int
        or type(fm) is not int
    ):
        raise ValueError("expected a four-leg block with separate integer tolerances")
    declared_order: Literal["ABBA", "BAAB"] = "ABBA" if order == "ABBA" else "BAAB"
    block = Block(
        declared_order,
        (label(c[0]), label(c[1]), label(c[2]), label(c[3])),
        (_leg(legs[0]), _leg(legs[1]), _leg(legs[2]), _leg(legs[3])),
    )
    voltage = mean_screen(block, "voltage", vm)
    frequency = mean_screen(block, "frequency", fm)
    adjusted = None
    if x["affine"] is not None:
        mod = fields(x["affine"], "basis plane domain_mv slope_uw_per_v")
        model = AffineBound(
            _plane(mod["plane"]),
            label(mod["basis"]),
            Bounds(*pair(mod["domain_mv"])),
            Bounds(*pair(mod["slope_uw_per_v"])),
        )
        adjusted = affine_what_if(block, model, fm)
    return {
        "schema": 1,
        "evidence": "synthetic",
        "as_run_uw": contrast(block.order, tuple(r.power_uw for r in block.legs)),
        "time_shift_us": midpoint_shift_us(block),
        "voltage_mean_mv": asdict(voltage),
        "frequency_mean_mhz": asdict(frequency),
        "voltage_worst_pair_mv": asdict(worst_pair_screen(block, "voltage", vm)),
        "frequency_worst_pair_mhz": asdict(worst_pair_screen(block, "frequency", fm)),
        "voltage_only_what_if_uw": adjusted,
    }


def _exact(v: object) -> list[int]:
    if isinstance(v, Fraction):
        return [v.numerator, v.denominator]
    raise TypeError("invalid replay output")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        obj = replay(load_json(args.input))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(obj, indent=2, sort_keys=True, default=_exact))


if __name__ == "__main__":
    main()
