"""Fixed-roster sensitivity for otherwise qualified pilot block contrasts."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval


@dataclass(frozen=True)
class PlannedBlock:
    """One equal-weight planned block, spanning both legs on the roster clock."""

    block_id: str
    span: MeterInterval

    def __post_init__(self) -> None:
        if not self.block_id.strip():
            raise ValueError("planned block needs an identifier")


@dataclass(frozen=True)
class Roster:
    """Freeze the target scope and planned blocks before accepting outcomes."""

    scope: str
    blocks: tuple[PlannedBlock, ...]

    def __post_init__(self) -> None:
        if not self.scope.strip() or not self.blocks:
            raise ValueError("scope and nonempty roster required")
        if len({b.block_id for b in self.blocks}) != len(self.blocks):
            raise ValueError("duplicate planned block")
        spans = sorted((b.span for b in self.blocks), key=lambda s: s.start_us)
        if any(a.end_us > b.start_us for a, b in zip(spans, spans[1:], strict=False)):
            raise ValueError("planned block windows overlap")


Service = Literal["met", "failed", "unknown"]


@dataclass(frozen=True)
class BlockRecord:
    """Externally qualified outcome; positive delta means higher candidate power."""

    block_id: str
    scope: str
    service: Service
    capture_ids: tuple[str, str] | None
    delta_uw: Bounds | None

    def __post_init__(self) -> None:
        if not self.block_id.strip() or not self.scope.strip():
            raise ValueError("record identity and scope required")
        if self.service not in ("met", "failed", "unknown"):
            raise ValueError("unknown service state")
        if self.capture_ids is not None:
            if (
                len(self.capture_ids) != 2
                or not all(value.strip() for value in self.capture_ids)
                or self.capture_ids[0] == self.capture_ids[1]
            ):
                raise ValueError("two distinct leg capture IDs required")
        if self.service == "met" and self.capture_ids is None:
            raise ValueError("matched service requires two linked captures")
        if self.delta_uw is not None and self.service != "met":
            raise ValueError("power contrast requires matched service")


def bind_records(
    roster: Roster, records: tuple[BlockRecord, ...]
) -> tuple[BlockRecord | None, ...]:
    """Preserve absent planned entries and reject cross-block capture reuse."""
    planned = {b.block_id for b in roster.blocks}
    indexed: dict[str, BlockRecord] = {}
    used: set[str] = set()
    for record in records:
        if record.scope != roster.scope or record.block_id not in planned:
            raise ValueError("outcome is outside the planned roster scope")
        if record.block_id in indexed:
            raise ValueError("multiple outcomes for one planned block")
        if record.capture_ids is not None:
            if used.intersection(record.capture_ids):
                raise ValueError("capture reused across blocks")
            used.update(record.capture_ids)
        indexed[record.block_id] = record
    return tuple(indexed.get(b.block_id) for b in roster.blocks)


RatioRange = tuple[Fraction, Fraction]


def _mean(values: tuple[Bounds, ...]) -> RatioRange | None:
    if not values:
        return None
    n = len(values)
    return Fraction(sum(v.lower for v in values), n), Fraction(sum(v.upper for v in values), n)


@dataclass(frozen=True)
class Audit:
    measured_blocks: tuple[str, ...]
    missing_meter: tuple[str, ...]
    failed_service: tuple[str, ...]
    unknown_service: tuple[str, ...]
    absent_blocks: tuple[str, ...]
    observed_mean_uw: RatioRange | None
    roster_mean_uw: RatioRange | None


def audit(roster: Roster, records: tuple[BlockRecord, ...]) -> Audit:
    """Show the complete-case mean separately from the complete-roster mean."""
    measured: list[str] = []
    meter: list[str] = []
    failed: list[str] = []
    unknown: list[str] = []
    absent: list[str] = []
    values: list[Bounds] = []
    for block, record in zip(roster.blocks, bind_records(roster, records), strict=True):
        key = block.block_id
        if record is None:
            absent.append(key)
        elif record.service == "failed":
            failed.append(key)
        elif record.service == "unknown":
            unknown.append(key)
        elif record.delta_uw is None:
            meter.append(key)
        else:
            measured.append(key)
            values.append(record.delta_uw)
    mean = _mean(tuple(values))
    return Audit(
        tuple(measured),
        tuple(meter),
        tuple(failed),
        tuple(unknown),
        tuple(absent),
        mean,
        mean if len(measured) == len(roster.blocks) else None,
    )


@dataclass(frozen=True)
class MissingMeterEnvelope:
    """An externally justified, predeclared bound for one missing contrast."""

    block_id: str
    scope: str
    delta_uw: Bounds
    rationale: str

    def __post_init__(self) -> None:
        if not all(text.strip() for text in (self.block_id, self.scope, self.rationale)):
            raise ValueError("envelope needs block, scope and rationale")


def sensitivity(
    roster: Roster, records: tuple[BlockRecord, ...], envelopes: tuple[MissingMeterEnvelope, ...]
) -> RatioRange | None:
    """Condition on supplied bounds only where service was observed to match."""
    report = audit(roster, records)
    bounds: dict[str, Bounds] = {}
    for entry in envelopes:
        if entry.scope != roster.scope or entry.block_id not in report.missing_meter:
            raise ValueError("envelope applies only to a service-qualified missing meter block")
        if entry.block_id in bounds:
            raise ValueError("duplicate envelope")
        bounds[entry.block_id] = entry.delta_uw
    if report.failed_service or report.unknown_service or report.absent_blocks:
        return None
    if len(bounds) != len(report.missing_meter):
        return None
    observed = tuple(r.delta_uw for r in records if r.delta_uw is not None)
    return _mean((*observed, *bounds.values()))


def tie_threshold(roster: Roster, records: tuple[BlockRecord, ...]) -> RatioRange | None:
    """Missing-block mean that would tie, conditional on the observed interval."""
    report = audit(roster, records)
    if (
        not report.measured_blocks
        or not report.missing_meter
        or report.failed_service
        or report.unknown_service
        or report.absent_blocks
        or report.observed_mean_uw is None
    ):
        return None
    lo, hi = report.observed_mean_uw
    scale = Fraction(len(report.measured_blocks), len(report.missing_meter))
    return -hi * scale, -lo * scale


Direction = Literal["candidate_lower", "reference_lower", "unresolved", "unavailable"]


def ordering(interval: RatioRange | None) -> Direction:
    """Treat an equality endpoint as unresolved, not a proven ordering."""
    if interval is None:
        return "unavailable"
    if interval[1] < 0:
        return "candidate_lower"
    if interval[0] > 0:
        return "reference_lower"
    return "unresolved"
