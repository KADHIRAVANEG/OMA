"""Screen two copied cumulative energy rows before building a pilot meter bin."""

import argparse
import json
import re
from fractions import Fraction
from pathlib import Path

from oma.meter_counter import CounterReading, counter_energy
from oma.meter_coverage import MeterInterval
from oma.meter_display import reading_bounds

_DECIMAL = re.compile(r"[+]?[0-9]{1,18}(?:\.[0-9]{1,18})?(?:[eE]([+-]?[0-9]{1,2}))?")


def _decimal(text: object) -> Fraction:
    match = _DECIMAL.fullmatch(text) if isinstance(text, str) else None
    if match is None or abs(int(match[1] or "0")) > 12 or not isinstance(text, str):
        raise ValueError("expected an unsigned decimal string with optional bounded exponent")
    return Fraction(text)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields: dict[str, object] = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate field: {key}")
        fields[key] = value
    return fields


def _fields(raw: object, keys: str) -> dict[str, object]:
    if not isinstance(raw, dict) or set(raw) != set(keys.split()):
        raise ValueError(f"expected fields: {keys}")
    return raw


def _identity(text: object) -> str:
    if not isinstance(text, str) or not text.strip() or text != text.strip():
        raise ValueError("expected a nonblank, unpadded identity or token")
    return text


def _integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected an integer")
    return value


def _reading(raw: object) -> CounterReading:
    row = _fields(raw, "time_us channel epoch reading increment unit quantization")
    bounds = reading_bounds(
        _decimal(row["reading"]),
        increment=_decimal(row["increment"]),
        unit=_identity(row["unit"]),
        quantization=_identity(row["quantization"]),
    )
    return CounterReading(
        _integer(row["time_us"]), _identity(row["channel"]), _identity(row["epoch"]), bounds
    )


def normalize(raw: bytes) -> dict[str, object]:
    """Never report display rounding as qualified energy or supply a meter-bin file."""
    data = _fields(
        json.loads(raw, object_pairs_hook=_unique),
        "schema capture boundary start_us end_us start stop continuity_witness",
    )
    if _integer(data["schema"]) != 1:
        raise ValueError("unsupported schema")
    capture = _identity(data["capture"])
    boundary = _identity(data["boundary"])
    window = MeterInterval(_integer(data["start_us"]), _integer(data["end_us"]))
    before, after = _reading(data["start"]), _reading(data["stop"])
    witness = data["continuity_witness"]
    if witness is not None:
        _identity(witness)
    energy = None if witness is None else counter_energy(window, before, after, continuous=True)
    return {
        "capture": capture,
        "boundary": boundary,
        "source_rows": [data["start"], data["stop"]],
        "continuity_witness": witness,
        "observed_window_us": [window.start_us, window.end_us],
        "display_only_uj": None if energy is None else [energy.lo, energy.hi],
        "qualified_energy": None,
        "status": "continuity_unverified" if energy is None else "display_rounding_only",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    try:
        result = normalize(args.export.read_bytes())
    except (ArithmeticError, OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
