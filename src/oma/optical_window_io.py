"""Replay a declared two-sided receiver window without modifying the matched-link model."""

import argparse
import hashlib
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from typing import cast

from oma.optical_window import (
    OpticalScope,
    PadOption,
    PassivePath,
    Rail,
    Receiver,
    ScopedSource,
    check_received,
    compare_pad_options,
    guaranteed_nominal_pad,
    guaranteed_reach,
    incompatible_scopes,
    received_dbm,
)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data: dict[str, object] = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate field {key}")
        data[key] = value
    return data


def _fields(value: object, names: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise ValueError(f"expected exactly these fields: {names}")
    return cast(dict[str, object], value)


def _number(value: object) -> Fraction:
    if type(value) is int or isinstance(value, str):
        try:
            return Fraction(value)
        except (ZeroDivisionError, ValueError) as error:
            raise ValueError("expected a finite rational or decimal string") from error
    raise ValueError("use integer or exact decimal/rational string, not JSON float")


def _array(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("expected array")
    return value


def _rail(value: object) -> Rail:
    vals = _array(value)
    if len(vals) != 2:
        raise ValueError("expected two interval endpoints")
    return Rail(_number(vals[0]), _number(vals[1]))


def _text(value: object) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("expected a nonempty canonical string")
    return value


def _source(value: object) -> ScopedSource:
    data = _fields(value, "evidence_id scope")
    scope = _fields(
        data["scope"],
        "metric wavelength_band service_profile environment_id launch_plane receive_plane",
    )
    metric = scope["metric"]
    if metric not in ("average_power", "modulation_amplitude"):
        raise ValueError("unknown optical power metric")
    return ScopedSource(
        OpticalScope(
            metric,
            _text(scope["wavelength_band"]),
            _text(scope["service_profile"]),
            _text(scope["environment_id"]),
            _text(scope["launch_plane"]),
            _text(scope["receive_plane"]),
        ),
        _text(data["evidence_id"]),
    )


def _pad(value: object) -> PadOption:
    data = _fields(value, "option_id nominal_db tolerance_db")
    return PadOption(
        _text(data["option_id"]), _number(data["nominal_db"]), _number(data["tolerance_db"])
    )


def replay(raw: bytes) -> dict[str, object]:
    record = _fields(
        json.loads(raw.decode("utf-8"), object_pairs_hook=_unique),
        "schema launch path receiver distances_m nominal_pad_tolerance_db pads",
    )
    if type(record["schema"]) is not int or record["schema"] != 1:
        raise ValueError("unsupported optical receiver screen schema")
    l_data = _fields(record["launch"], "dbm source")
    p_data = _fields(record["path"], "fixed_db slope_db_per_m source")
    r_data = _fields(
        record["receiver"],
        "sensitivity_dbm overload_dbm weak_reserve_db bright_reserve_db source",
    )
    launch = _rail(l_data["dbm"])
    path = PassivePath(_rail(p_data["fixed_db"]), _rail(p_data["slope_db_per_m"]))
    rx = Receiver(
        _rail(r_data["sensitivity_dbm"]),
        _rail(r_data["overload_dbm"]),
        _number(r_data["weak_reserve_db"]),
        _number(r_data["bright_reserve_db"]),
    )
    sources = tuple(_source(item["source"]) for item in (l_data, p_data, r_data))
    mismatch = incompatible_scopes(sources[0], sources[1], sources[2])
    report: dict[str, object] = {
        "schema": 1,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "evidence_ids": tuple(x.evidence_id for x in sources),
        "optical_scope": asdict(sources[0].scope),
        "scope_issues": mismatch,
        "qualification": "scalar_declared_bounds_only_not_hardware_or_ber_validation",
        "guaranteed_unpadded_reach": None,
        "distances": None,
    }
    distances = [_number(x) for x in _array(record["distances_m"])]
    tolerance = _number(record["nominal_pad_tolerance_db"])
    pads = tuple(_pad(x) for x in _array(record["pads"]))
    if not distances or any(d < 0 for d in distances) or len(set(distances)) != len(distances):
        raise ValueError("require distinct nonnegative distances")
    if tolerance < 0 or len({c.option_id for c in pads}) != len(pads):
        raise ValueError("require nonnegative tolerance and unique pad options")
    if mismatch:
        return report
    reach = guaranteed_reach(launch, path, rx)
    report["guaranteed_unpadded_reach"] = asdict(reach) if reach is not None else None
    rows = []
    for d in distances:
        pad = guaranteed_nominal_pad(
            launch, path, rx, distance_m=d, symmetric_tolerance_db=tolerance
        )
        rows.append(
            {
                "distance_m": d,
                "unpadded": asdict(check_received(received_dbm(launch, path.loss_at(d)), rx)),
                "nominal_pad_db": asdict(pad) if pad is not None else None,
                "options": tuple(
                    asdict(x)
                    for x in compare_pad_options(launch, path, rx, distance_m=d, candidates=pads)
                ),
            }
        )
    report["distances"] = rows
    return report


def _encode(value: object) -> str:
    if isinstance(value, Fraction):
        return str(value)
    raise TypeError("unexpected result type")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_json", type=Path)
    args = parser.parse_args(argv)
    try:
        result = replay(args.case_json.read_bytes())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, default=_encode, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
