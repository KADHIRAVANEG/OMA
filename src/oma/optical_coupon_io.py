"""Replay exact optical coupon loss bounds with no instrument or dataset access."""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.optical_coupon import (
    CouplingContrast,
    CouponObservation,
    OpticsSetup,
    intermediate_check,
    interpret,
    minimum_spacing_mm,
    propagation_contrast,
    slope,
)
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_replay_suite import load_json


def _integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected integer unit or denominator")
    return value


def _coupon(value: object) -> CouponObservation:
    row = fields(value, "setup trace length_mm loss_mdb")
    s = fields(row["setup"], "regime wavelength_pm launch collection reference_planes")
    return CouponObservation(
        OpticsSetup(
            label(s["regime"]),
            _integer(s["wavelength_pm"]),
            label(s["launch"]),
            label(s["collection"]),
            label(s["reference_planes"]),
        ),
        label(row["trace"]),
        Bounds(*pair(row["length_mm"])),
        Bounds(*pair(row["loss_mdb"])),
    )


def _coupling(value: object) -> CouplingContrast | None:
    if value is None:
        return None
    row = fields(value, "short_trace long_trace basis contrast_mdb")
    return CouplingContrast(
        label(row["short_trace"]),
        label(row["long_trace"]),
        label(row["basis"]),
        Bounds(*pair(row["contrast_mdb"])),
    )


def replay(value: object) -> dict[str, object]:
    d = fields(value, "short long coupling assume_passive_slope spacing_plan holdout")
    a, b = _coupon(d["short"]), _coupon(d["long"])
    coupling = _coupling(d["coupling"])
    passive = d["assume_passive_slope"]
    if type(passive) is not bool:
        raise ValueError("assume_passive_slope must be explicitly boolean")
    result: dict[str, object] = {
        "kind": "optical_coupon_sensitivity",
        "short_trace": a.trace,
        "long_trace": b.trace,
        "propagation_contrast_mdb": None,
        "slope": asdict(interpret(slope(a, b, coupling), assume_passive_slope=passive)),
        "minimum_spacing_mm": None,
        "intermediate_check": None,
    }
    contrast = propagation_contrast(a, b, coupling)
    if contrast is not None:
        result["propagation_contrast_mdb"] = [contrast.lower, contrast.upper]
    if d["spacing_plan"] is not None:
        spec = fields(
            d["spacing_plan"], "reading_half_widths_mdb coupling_half_width_mdb target_mdb_per_mm"
        )
        numerator, denominator = pair(spec["target_mdb_per_mm"])
        if denominator <= 0:
            raise ValueError("precision denominator must be positive")
        result["minimum_spacing_mm"] = minimum_spacing_mm(
            pair(spec["reading_half_widths_mdb"]),
            _integer(spec["coupling_half_width_mdb"]),
            Fraction(numerator, denominator),
        )
    if d["holdout"] is not None:
        h = fields(d["holdout"], "middle coupling_to_short tolerance_mdb")
        result["intermediate_check"] = asdict(
            intermediate_check(
                a,
                _coupon(h["middle"]),
                b,
                coupling,
                _coupling(h["coupling_to_short"]),
                _integer(h["tolerance_mdb"]),
            )
        )
    return result


def _exact(value: object) -> list[int]:
    if isinstance(value, Fraction):
        return [value.numerator, value.denominator]
    raise TypeError(f"Unexpected report value {value!r}")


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
