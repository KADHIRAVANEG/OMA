"""Replay a matched-link benchmark and verify a previously saved JSON report."""

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from oma.matched_link import run, unique_config_object


def reject_constant(token: str) -> object:
    raise ValueError(f"non-JSON numeric constant: {token}")


def read_json(data: bytes, label: str) -> object:
    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_config_object,
            parse_constant=reject_constant,
        )
    except ValueError as error:
        raise ValueError(f"{label}: {error}") from error


def first_difference(expected: object, observed: object, path: str = "$") -> str | None:
    """Compare report data, ignoring object order and whitespace but not value types."""
    if type(expected) is not type(observed):
        return path
    if isinstance(expected, Mapping) and isinstance(observed, Mapping):
        for key in expected:
            child = f"{path}[{json.dumps(key)}]"
            if key not in observed:
                return child
            if (difference := first_difference(expected[key], observed[key], child)) is not None:
                return difference
        for key in observed.keys() - expected.keys():
            return f"{path}[{json.dumps(key)}]"
        return None
    if (
        isinstance(expected, Sequence)
        and isinstance(observed, Sequence)
        and not isinstance(expected, str)
    ):
        if len(expected) != len(observed):
            return f"{path}[length]"
        for index, (before, after) in enumerate(zip(expected, observed, strict=True)):
            if (difference := first_difference(before, after, f"{path}[{index}]")) is not None:
                return difference
        return None
    return None if expected == observed else path


def verify(config_bytes: bytes, report_bytes: bytes) -> int:
    """Return the number of replayed cases if the entire saved report matches."""
    config = read_json(config_bytes, "input")
    replay = run(config)
    # Validate that the same report can actually be emitted as finite JSON.
    json.dumps(replay, allow_nan=False)
    saved = read_json(report_bytes, "report")
    if (difference := first_difference(replay, saved)) is not None:
        raise ValueError(f"report differs from replay at {difference}")
    return len(replay["cases"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="original benchmark input JSON")
    parser.add_argument("report", type=Path, help="saved benchmark report JSON")
    args = parser.parse_args()
    try:
        cases = verify(args.config.read_bytes(), args.report.read_bytes())
    except (OSError, OverflowError, ValueError) as error:
        parser.exit(2, f"oma matched-link audit: {error}\n")
    print(f"Verified {cases} modeled cases against the supplied input.")


if __name__ == "__main__":
    main()
