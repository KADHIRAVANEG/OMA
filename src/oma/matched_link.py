"""Bounded, idealized full-duplex link comparison; no hardware predictions."""

import argparse
import csv
import json
import math
from dataclasses import asdict, dataclass, fields
from fractions import Fraction
from io import StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Literal

from oma.models import C_M_S

DIRECTION_RATE_BPS = 32_000_000_000
DIRECTIONS = 2
Feasibility = Literal["within_budget", "uncertain", "over_budget"]


def number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError(f"{label} must be numeric")
    if not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    return float(value)


@dataclass(frozen=True)
class Bounds:
    """Closed range. This is not a probability distribution."""

    lo: float
    hi: float

    def __post_init__(self) -> None:
        if number(self.lo, "lower endpoint") > number(self.hi, "upper endpoint"):
            raise ValueError("lower endpoint must not exceed upper endpoint")

    @classmethod
    def parse(cls, value: object, label: str) -> "Bounds":
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError(f"{label} must be [low, high]")
        return cls(number(value[0], label), number(value[1], label))

    def add(self, other: "Bounds") -> "Bounds":
        return Bounds(self.lo + other.lo, self.hi + other.hi)

    def minus(self, other: "Bounds") -> "Bounds":
        return Bounds(self.lo - other.hi, self.hi - other.lo)

    def scale(self, factor: float) -> "Bounds":
        if factor < 0:
            raise ValueError("this study only scales intervals by nonnegative numbers")
        return Bounds(self.lo * factor, self.hi * factor)


@dataclass(frozen=True)
class Medium:
    # All power bounds are total watts for both directions and both ends.
    idle_w: Bounds
    incremental_full_load_w: Bounds
    fixed_loss_db: Bounds
    loss_per_m_db: Bounds
    allowed_loss_db: Bounds
    effective_index: Bounds
    endpoint_latency_ns: Bounds

    def __post_init__(self) -> None:
        for field in fields(self):
            if getattr(self, field.name).lo < 0:
                raise ValueError(f"{field.name} must be nonnegative")
        if self.effective_index.lo < 1:
            raise ValueError("effective_index must be at least 1")

    @classmethod
    def parse(cls, value: object) -> "Medium":
        names = {field.name for field in fields(cls)}
        if not isinstance(value, dict) or set(value) != names:
            raise ValueError(
                f"medium must contain exactly these fields: {', '.join(sorted(names))}"
            )
        return cls(**{key: Bounds.parse(val, key) for key, val in value.items()})

    def exact_margin(self, distance_m: Fraction) -> tuple[Fraction, Fraction]:
        """Calculate the same closed loss box from decimal input spellings."""
        if distance_m < 0:
            raise ValueError("distance_m must be nonnegative")
        fixed, slope, allowed = self.fixed_loss_db, self.loss_per_m_db, self.allowed_loss_db
        return (
            decimal_value(allowed.lo)
            - decimal_value(fixed.hi)
            - decimal_value(slope.hi) * distance_m,
            decimal_value(allowed.hi)
            - decimal_value(fixed.lo)
            - decimal_value(slope.lo) * distance_m,
        )

    def margin(self, distance_m: float) -> Bounds:
        """Display legacy floating approximations away from sign-sensitive boundaries.

        Use the exact-converted endpoints if rounding reverses either sign
        (including an exact zero). Classification always uses exact_margin.
        This preserves the frozen historical numerical output otherwise.
        """
        approx = self.allowed_loss_db.minus(
            self.fixed_loss_db.add(self.loss_per_m_db.scale(distance_m))
        )
        exact = self.exact_margin(decimal_value(distance_m))
        if any(
            (a > 0, a < 0) != (b > 0, b < 0)
            for a, b in zip((approx.lo, approx.hi), exact, strict=True)
        ):
            return Bounds(float(exact[0]), float(exact[1]))
        return approx


def gate(margin: Bounds | tuple[Fraction, Fraction]) -> Feasibility:
    lo, hi = (margin.lo, margin.hi) if isinstance(margin, Bounds) else margin
    if lo >= 0:
        return "within_budget"
    if hi < 0:
        return "over_budget"
    return "uncertain"


def decimal_value(value: float) -> Fraction:
    """Treat the shortest round-trippable decimal spelling as the input value."""
    return Fraction(str(value))


def strict_negative_domain(
    intercept: float | Fraction, slope: float | Fraction
) -> dict[str, float | bool | str] | None:
    """Intersection of a + b*u < 0 with 0 < u <= 1.

    Numeric endpoints are display approximations. When the exact boundary
    differs from the decimal spelling of its display value, also provide its
    exact rational representation; this is authoritative for membership.
    """
    intercept = intercept if isinstance(intercept, Fraction) else decimal_value(intercept)
    slope = slope if isinstance(slope, Fraction) else decimal_value(slope)

    def domain(
        lower: Fraction | int, upper: Fraction | int, include_upper: bool
    ) -> dict[str, float | bool | str]:
        result: dict[str, float | bool | str] = {}
        for key, exact in (("lower", lower), ("upper", upper)):
            # Preserve the existing JSON representation for exact 0 and 1.
            displayed = exact if isinstance(exact, int) else float(exact)
            result[key] = displayed
        result["include_lower"] = False
        result["include_upper"] = include_upper
        for key, exact in (("lower", lower), ("upper", upper)):
            display = float(exact)
            if decimal_value(display) != exact:
                result[f"{key}_exact"] = str(exact)
        return result

    if slope == 0:
        return domain(0, 1, True) if intercept < 0 else None
    crossing = -intercept / slope
    if slope > 0:
        if crossing <= 0:
            return None
        return domain(0, crossing if crossing < 1 else 1, crossing > 1)
    if crossing >= 1:
        return None
    return domain(crossing if crossing > 0 else 0, 1, True)


def evaluate(
    copper: Medium,
    optical: Medium,
    distance_m: float,
    utilization: float,
    payload_fraction: float,
    frame_bits: int,
) -> dict[str, object]:
    if number(distance_m, "distance_m") < 0:
        raise ValueError("distance_m must be nonnegative")
    if not 0 <= number(utilization, "utilization") <= 1:
        raise ValueError("utilization must be in [0, 1]")
    if not 0 < number(payload_fraction, "payload_fraction") <= 1:
        raise ValueError("payload_fraction must be in (0, 1]")
    if not isinstance(frame_bits, int) or isinstance(frame_bits, bool) or frame_bits < 1:
        raise ValueError("frame_bits must be a positive integer")
    aggregate_raw_bps = DIRECTIONS * DIRECTION_RATE_BPS
    useful_ceiling = aggregate_raw_bps * utilization * payload_fraction
    serialization_ns = frame_bits * 1e9 / DIRECTION_RATE_BPS

    def medium_stats(medium: Medium) -> tuple[Feasibility, dict[str, object]]:
        margin = medium.margin(distance_m)
        state = gate(medium.exact_margin(decimal_value(distance_m)))
        power = medium.idle_w.add(medium.incremental_full_load_w.scale(utilization))
        latency = medium.endpoint_latency_ns.add(
            medium.effective_index.scale(distance_m * 1e9 / C_M_S)
        ).add(Bounds(serialization_ns, serialization_ns))
        is_feasible = state == "within_budget"
        return state, {
            "budget_status": state,
            "loss_margin_db": asdict(margin),
            "provisioned_power_w": asdict(power),
            "useful_ceiling_aggregate_bps": useful_ceiling if is_feasible else None,
            "one_way_frame_latency_ns": (
                asdict(latency) if is_feasible and utilization > 0 else None
            ),
            "energy_per_useful_bit_pj": (
                asdict(power.scale(1e12 / useful_ceiling))
                if is_feasible and useful_ceiling > 0
                else None
            ),
        }

    cu_state, cu = medium_stats(copper)
    op_state, op = medium_stats(optical)
    both_feasible = cu_state == op_state == "within_budget"
    comparison = "not_comparable"
    delta = None
    advantages = None
    if both_feasible:
        # Evaluate both the domain and each point from the same exact affine envelope.
        # Subtracting binary floats first can turn a touching bound into a strict winner.
        def difference(opt: Bounds, cu: Bounds) -> tuple[Fraction, Fraction]:
            return (
                decimal_value(opt.lo) - decimal_value(cu.hi),
                decimal_value(opt.hi) - decimal_value(cu.lo),
            )

        idle_lo, idle_hi = difference(optical.idle_w, copper.idle_w)
        load_lo, load_hi = difference(
            optical.incremental_full_load_w, copper.incremental_full_load_w
        )
        advantages = {
            "optical_lower": strict_negative_domain(idle_hi, load_hi),
            "copper_lower": strict_negative_domain(-idle_lo, -load_lo),
        }
        if useful_ceiling > 0:
            u = decimal_value(utilization)
            delta_lo, delta_hi = idle_lo + load_lo * u, idle_hi + load_hi * u
            delta = Bounds(float(delta_lo), float(delta_hi))
            if delta_hi < 0:
                comparison = "optical_lower_throughout_bounds"
            elif delta_lo > 0:
                comparison = "copper_lower_throughout_bounds"
            elif delta_lo == delta_hi == 0:
                comparison = "equal_throughout_bounds"
            else:
                comparison = "no_strict_advantage_throughout_bounds"
    return {
        "distance_m": distance_m,
        "utilization_per_direction": utilization,
        "copper": cu,
        "optical": op,
        "comparison": comparison,
        "optical_minus_copper_power_w": asdict(delta) if delta is not None else None,
        "strict_advantage_utilization_domains": advantages,
    }


def run(config: object) -> dict[str, Any]:
    names = {
        "classification",
        "copper",
        "distance_m",
        "frame_bits",
        "optical",
        "payload_fraction",
        "utilization",
    }
    if not isinstance(config, dict) or set(config) != names:
        raise ValueError(f"config must contain exactly these fields: {', '.join(sorted(names))}")
    if config["classification"] != "hypothetical_sensitivity":
        raise ValueError("only hypothetical_sensitivity comparisons are supported")
    copper, optical = Medium.parse(config["copper"]), Medium.parse(config["optical"])
    cases: list[dict[str, object]] = []
    axes: dict[str, list[float]] = {}
    for name in ("distance_m", "utilization"):
        if not isinstance(config[name], list) or not config[name]:
            raise ValueError(f"{name} must be a nonempty list")
        values = [number(value, name) for value in config[name]]
        if len(set(values)) != len(values):
            raise ValueError(f"{name} must contain distinct modeled coordinates")
        axes[name] = values
    for distance in axes["distance_m"]:
        for load in axes["utilization"]:
            cases.append(
                evaluate(
                    copper,
                    optical,
                    distance,
                    load,
                    number(config["payload_fraction"], "payload_fraction"),
                    config["frame_bits"],
                )
            )
    return {
        "classification": "hypothetical_sensitivity",
        "direction_rate_bps": DIRECTION_RATE_BPS,
        "directions": DIRECTIONS,
        "assumptions": config,
        "cases": cases,
    }


def unique_config_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate configuration key: {key!r}")
        result[key] = value
    return result


# Keep the portable table explicit. CSV is a view of the JSON, not a replacement
# for its assumptions, frame latency, or full utilization-domain metadata.
CSV_CASE_COLUMNS = ("distance_m", "utilization_per_direction", "comparison")
CSV_MEDIUM_COLUMNS = ("budget_status", "useful_ceiling_aggregate_bps")
CSV_BOUND_COLUMNS = ("loss_margin_db", "provisioned_power_w", "energy_per_useful_bit_pj")
CSV_MEDIA = ("copper", "optical")
CSV_ENDPOINTS = ("lo", "hi")
CSV_DELTA = "optical_minus_copper_power_w"


def _csv_bounds(bounds: dict[str, float] | None) -> list[float | None]:
    return [bounds[key] if bounds is not None else None for key in CSV_ENDPOINTS]


def serialize_csv(report: dict[str, Any]) -> str:
    """Flatten case rows with explicit units and empty cells for withheld metrics."""
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    headers = ["classification", "direction_rate_bps", "directions", *CSV_CASE_COLUMNS]
    for medium in CSV_MEDIA:
        headers.extend(f"{medium}_{key}" for key in CSV_MEDIUM_COLUMNS)
        headers.extend(
            f"{medium}_{key}_{bound}" for key in CSV_BOUND_COLUMNS for bound in CSV_ENDPOINTS
        )
    headers.extend(f"{CSV_DELTA}_{bound}" for bound in CSV_ENDPOINTS)
    writer.writerow(headers)
    for case in report["cases"]:
        values = [report["classification"], report["direction_rate_bps"], report["directions"]]
        values.extend(case[key] for key in CSV_CASE_COLUMNS)
        for medium in CSV_MEDIA:
            stats = case[medium]
            values.extend(stats[key] for key in CSV_MEDIUM_COLUMNS)
            for key in CSV_BOUND_COLUMNS:
                values.extend(_csv_bounds(stats[key]))
        values.extend(_csv_bounds(case[CSV_DELTA]))
        if any(isinstance(value, float) and not math.isfinite(value) for value in values):
            raise ValueError("CSV results must be finite")
        writer.writerow(values)
    return stream.getvalue()


def write_report(path: Path, report: dict[str, Any], *, output_format: str = "json") -> None:
    """Write a complete report before replacing the destination directory entry."""
    payload = (
        serialize_csv(report)
        if output_format == "csv"
        else json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",  # Preserve the serializer's LF bytes on every host.
            dir=path.parent,
            prefix=".oma-report-",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--format", choices=("json", "csv"), default="json", dest="output_format")
    args = parser.parse_args()
    try:
        try:
            same_file = args.config.samefile(args.output)
        except FileNotFoundError:
            same_file = False
        if same_file:
            raise ValueError("output must not refer to the input configuration")
        if args.output.is_symlink():
            raise ValueError("output must not be a symbolic link")
        config = json.loads(
            args.config.read_text(encoding="utf-8"), object_pairs_hook=unique_config_object
        )
        write_report(args.output, run(config), output_format=args.output_format)
    except (OSError, ValueError) as error:
        parser.exit(2, f"oma matched-link: {error}\n")


if __name__ == "__main__":
    main()
