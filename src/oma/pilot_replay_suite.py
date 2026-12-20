"""Run a fixed manifest of offline OMA research replays."""

import argparse
import json
import math
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from oma import meter_aperture_io, pilot_block_roster_io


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


def load_json(path: Path) -> object:
    """Use the same strict JSON decoding for both manifests and fixtures."""
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique,
        parse_constant=_reject_constant,
        parse_float=_float,
    )


@dataclass(frozen=True)
class Case:
    name: str
    replay: str
    fixture: str
    claims: dict[str, object]


def _fields(value: object, required: set[str]) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != required:
        raise ValueError("expected fields: " + ", ".join(sorted(required)))
    return value


def _label(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", value):
        raise ValueError("case and replay names must be lowercase labels")
    return value


def parse_manifest(value: object) -> tuple[Case, ...]:
    data = _fields(value, {"schema", "kind", "cases"})
    if type(data["schema"]) is not int or data["schema"] != 1 or data["kind"] != "synthetic":
        raise ValueError("expected synthetic replay schema 1")
    records = data["cases"]
    if not isinstance(records, list) or not records:
        raise ValueError("replay manifest needs at least one case")
    cases = []
    names: set[str] = set()
    for record in records:
        row = _fields(record, {"name", "replay", "fixture", "claims"})
        name, method = _label(row["name"]), _label(row["replay"])
        if name in names:
            raise ValueError("duplicate case: " + name)
        names.add(name)
        fixture = row["fixture"]
        if not isinstance(fixture, str):
            raise ValueError("fixture must be a JSON file name")
        claims = row["claims"]
        if (
            not isinstance(claims, dict)
            or not claims
            or not all(isinstance(key, str) and key for key in claims)
        ):
            raise ValueError("each case needs explicit output claims")
        cases.append(Case(name, method, fixture, claims))
    return tuple(cases)


def fixture_path(root: Path, name: str) -> Path:
    """Confine fixtures to direct JSON children of the replay fixture directory."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.json", name):
        raise ValueError("expected a fixture basename ending in .json")
    directory = root.resolve()
    path = (directory / name).resolve()
    if path.parent != directory:
        raise ValueError("fixture must be inside the fixture directory")
    return path


def dispatch(replay: str, value: object) -> dict[str, object]:
    """Map stable names to known offline functions, never execute a manifest command."""
    if replay == "meter-aperture":
        return meter_aperture_io.replay(value)
    if replay == "block-roster":
        return pilot_block_roster_io.replay(value)
    raise ValueError("unsupported replay: " + replay)


def _encode_extra(value: object) -> list[int]:
    if isinstance(value, Fraction):
        return [value.numerator, value.denominator]
    raise TypeError(f"unsupported replay output: {type(value).__name__}")


def stable_json(value: object) -> str:
    """An exact common representation for structured and rational payloads."""
    return json.dumps(value, sort_keys=True, allow_nan=False, default=_encode_extra)


def compare_claims(result: dict[str, object], expected: dict[str, object]) -> tuple[str, ...]:
    """A missing key is not null, and booleans are not integer measurements."""
    return tuple(
        key
        for key, value in sorted(expected.items())
        if key not in result or stable_json(result[key]) != stable_json(value)
    )


def run(cases: tuple[Case, ...], fixtures: Path) -> dict[str, object]:
    """Attempt all registered cases and report discrepancies deterministically."""
    reports = []
    for case in cases:
        report: dict[str, object] = {"case": case.name, "fixture": case.fixture}
        try:
            actual = dispatch(case.replay, load_json(fixture_path(fixtures, case.fixture)))
            failed = compare_claims(actual, case.claims)
            report["expected"] = case.claims
            report["actual"] = {key: actual[key] for key in sorted(case.claims) if key in actual}
            report["mismatched"] = failed
            report["passed"] = not failed
        except (OSError, TypeError, ValueError) as exc:
            report.update(passed=False, error=type(exc).__name__, detail=str(exc))
        reports.append(report)
    return {
        "kind": "synthetic",
        "passed": sum(r["passed"] is True for r in reports),
        "total": len(cases),
        "reports": reports,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        cases = parse_manifest(load_json(args.manifest))
        report = run(cases, args.manifest.parent / "fixtures")
        print(stable_json(report))
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
