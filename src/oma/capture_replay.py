"""Offline verification of the pilot's normalized and bound acquisition inputs."""

import json
from typing import Any

from oma.paired_link import IntegerBounds


def _unique_object(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def read_object(raw: bytes) -> dict[str, Any]:
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def receiver_summary(raw: bytes) -> tuple[IntegerBounds, bool]:
    """Read unique useful bits and an independently evaluated directional service decision."""
    row = read_object(raw)
    if row.keys() != {"unique_payload_bits_lo", "unique_payload_bits_hi", "service_qualified"}:
        raise ValueError("receiver summary must declare unique payload-bit bounds and service")
    qualified = row["service_qualified"]
    if type(qualified) is not bool:
        raise ValueError("directional service decision must be boolean")
    return IntegerBounds(row["unique_payload_bits_lo"], row["unique_payload_bits_hi"]), qualified
