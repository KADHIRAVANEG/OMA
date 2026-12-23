"""Strict JSON decoding for offline research fixtures."""

import json
import math
from pathlib import Path


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def _reject_constant(token: str) -> object:
    raise ValueError(f"not a finite JSON number: {token}")


def _float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"nonfinite JSON number: {token}")
    return value


def decode_json(raw: bytes) -> object:
    """Use the same strict JSON decoding for both manifests and fixtures."""
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique,
        parse_constant=_reject_constant,
        parse_float=_float,
    )


def load_json(path: Path) -> object:
    return decode_json(path.read_bytes())
