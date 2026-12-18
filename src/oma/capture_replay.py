"""Offline verification of the pilot's normalized and bound acquisition inputs."""

import io
import json
from typing import Any

from oma.capture_identity import CapturedInput, PairPlan, TrialPlan, verify_trial
from oma.meter_comparison import MeteredLeg, compare_metered
from oma.meter_coverage import EnergyBin, MeterInterval
from oma.meter_coverage_io import read_bins
from oma.paired_link import IntegerBounds, Observation, PairedDecision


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


def build_leg(plan: TrialPlan, supplied: tuple[CapturedInput, ...]) -> MeteredLeg:
    """Rebuild a leg from bound data, never from an unrelated summary or its filename."""
    data = verify_trial(plan, supplied)
    fwd, fwd_ok = receiver_summary(data["forward_receiver"])
    rev, rev_ok = receiver_summary(data["reverse_receiver"])
    meter = plan.for_role("meter")
    local_bins = read_bins(io.StringIO(data["meter"].decode("utf-8"), newline=""))
    offset = meter.offset_to_trial_us
    bins = tuple(
        EnergyBin(
            MeterInterval(b.support.start_us + offset, b.support.end_us + offset), b.energy_uj
        )
        for b in local_bins
    )
    return MeteredLeg(
        Observation(plan.common.duration_us, fwd, rev, fwd_ok and rev_ok), plan.common, bins
    )


def compare_captures(
    pair: PairPlan,
    copper: tuple[CapturedInput, ...],
    optical: tuple[CapturedInput, ...],
    *,
    minimum_bps: int,
    tolerance_ppm: int,
) -> PairedDecision:
    """Only verified trial inputs reach the existing meter and service gates."""
    return compare_metered(
        build_leg(pair.copper, copper),
        build_leg(pair.optical, optical),
        minimum_bps=minimum_bps,
        tolerance_ppm=tolerance_ppm,
    )
