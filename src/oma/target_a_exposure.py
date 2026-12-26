"""Evaluate separate Target A diagnostic payload exposures from reviewed epoch summaries.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
A conditional zero-event screen, not a PHY BER instrument or raw-log validator.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import cast

from oma.engineering import zero_error_upper_bound

PAYLOAD_BITS = 64 * 8
FRAME_WIRE_BITS = 74 * 10
NOMINAL_BAUD = 250_000
INITIAL_BITS = 3_000_000
STRETCH_BITS = 2_996_000_000
# ceil(log(0.025) / log(1 - target)) for the two fixed targets.
# Planning is rounded up to whole payload frames by plan().
JOINT_INITIAL_BITS = 3_688_878
JOINT_STRETCH_BITS = 3_688_879_453


@dataclass(frozen=True)
class DirectionEpoch:
    """Manually reconciled increments from a single continuous run, not raw counters."""

    tx_completed_frames: int
    received_candidate_frames: int
    good_frames: int
    evaluated_payload_bits: int
    payload_mismatch_bits: int
    bad_headers: int
    bad_crc: int
    sequence_gaps: int
    reordered: int
    uart_errors: int
    overruns: int
    diagnostic_faults: int
    reset_refusals: int
    epoch_contiguous: bool
    capture_complete: bool
    both_paused_and_drained: bool
    sequence_reconciled: bool

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if field.name in EVIDENCE_FLAGS:
                if type(value) is not bool:
                    raise ValueError(f"{field.name} must be a boolean")
            elif type(value) is not int or value < 0:
                raise ValueError(f"{field.name} must be a nonnegative integer")


EVIDENCE_FLAGS = (
    "epoch_contiguous",
    "capture_complete",
    "both_paused_and_drained",
    "sequence_reconciled",
)
EVENT_COUNTS = (
    "payload_mismatch_bits",
    "bad_headers",
    "bad_crc",
    "sequence_gaps",
    "reordered",
    "uart_errors",
    "overruns",
    "diagnostic_faults",
    "reset_refusals",
)


def read_direction(value: object) -> DirectionEpoch | None:
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {f.name for f in fields(DirectionEpoch)}:
        raise ValueError("Direction must contain exactly the reviewed epoch fields or null")
    # The constructor independently checks all value types and signs.
    return DirectionEpoch(**value)


def direction_result(epoch: DirectionEpoch | None) -> dict[str, object]:
    if epoch is None:
        return {
            "eligible_payload_bits": None,
            "conditional_upper_95": None,
            "conditional_upper_97_5": None,
            "initial_screen": False,
            "stretch_screen": False,
            "simultaneous_initial_component": False,
            "simultaneous_stretch_component": False,
            "withheld_reasons": ["missing direction"],
        }

    reasons = [flag for flag in EVIDENCE_FLAGS if not getattr(epoch, flag)]
    reasons += [event for event in EVENT_COUNTS if getattr(epoch, event) != 0]
    if not (epoch.tx_completed_frames == epoch.received_candidate_frames == epoch.good_frames):
        reasons.append("transmitted/received/good frame counts do not reconcile")
    if epoch.evaluated_payload_bits != epoch.good_frames * PAYLOAD_BITS:
        reasons.append("payload denominator does not equal complete good frames")
    if epoch.evaluated_payload_bits == 0:
        reasons.append("zero exposure")

    bound = None if reasons else zero_error_upper_bound(epoch.evaluated_payload_bits)
    joint_bound = (
        None if reasons else zero_error_upper_bound(epoch.evaluated_payload_bits, confidence=0.975)
    )
    return {
        "epoch_summary": asdict(epoch),
        "eligible_payload_bits": None if reasons else epoch.evaluated_payload_bits,
        "conditional_upper_95": bound,
        "conditional_upper_97_5": joint_bound,
        "initial_screen": (
            bound is not None and epoch.evaluated_payload_bits >= INITIAL_BITS and bound <= 1e-6
        ),
        "stretch_screen": (
            bound is not None and epoch.evaluated_payload_bits >= STRETCH_BITS and bound <= 1e-9
        ),
        "simultaneous_initial_component": (
            joint_bound is not None
            and epoch.evaluated_payload_bits >= JOINT_INITIAL_BITS
            and joint_bound <= 1e-6
        ),
        "simultaneous_stretch_component": (
            joint_bound is not None
            and epoch.evaluated_payload_bits >= JOINT_STRETCH_BITS
            and joint_bound <= 1e-9
        ),
        "withheld_reasons": reasons,
    }


def plan(bits: int) -> dict[str, int | float]:
    if type(bits) is not int or bits <= 0:
        raise ValueError("Planning sample must be a positive integer")
    frames = (bits + PAYLOAD_BITS - 1) // PAYLOAD_BITS
    actual_bits = frames * PAYLOAD_BITS
    return {
        "required_bits_per_direction": bits,
        "complete_frames_per_direction": frames,
        "rounded_payload_bits_per_direction": actual_bits,
        "ideal_serialization_seconds_per_direction": frames * FRAME_WIRE_BITS / NOMINAL_BAUD,
    }


def evaluate_pair(
    a_to_b: DirectionEpoch | None, b_to_a: DirectionEpoch | None
) -> dict[str, object]:
    """No pooling: each separately identified direction must meet its own threshold."""
    forward = direction_result(a_to_b)
    reverse = direction_result(b_to_a)
    return {
        "scope": "Conditional payload summaries only; not PHY BER or hardware validation",
        "confidence": "95% per direction; 97.5% per direction for simultaneous 95% coverage",
        "a_to_b": forward,
        "b_to_a": reverse,
        "both_initial_screens": forward["initial_screen"] is True
        and reverse["initial_screen"] is True,
        "both_stretch_screens": forward["stretch_screen"] is True
        and reverse["stretch_screen"] is True,
        # The older both_* fields are the AND of marginal 95% decisions.
        # The new pair decisions use the per-direction 97.5% bounds instead.
        "simultaneous_95_initial_screen": forward["simultaneous_initial_component"] is True
        and reverse["simultaneous_initial_component"] is True,
        "simultaneous_95_stretch_screen": forward["simultaneous_stretch_component"] is True
        and reverse["simultaneous_stretch_component"] is True,
        "planning_only": {
            "initial": plan(INITIAL_BITS),
            "stretch": plan(STRETCH_BITS),
            "simultaneous_95_initial": plan(JOINT_INITIAL_BITS),
            "simultaneous_95_stretch": plan(JOINT_STRETCH_BITS),
            "one_hour_ideal_complete_frames_per_direction": (
                3600 * NOMINAL_BAUD // FRAME_WIRE_BITS
            ),
        },
        "physical_validation": False,
    }


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_report(value: object) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != {"evidence_kind", "a_to_b", "b_to_a"}:
        raise ValueError(
            "Provide evidence_kind, a_to_b and b_to_a (null for unavailable direction)"
        )
    pair = cast(dict[str, object], value)
    if pair["evidence_kind"] not in ("synthetic_control", "operator_reviewed_summary"):
        raise ValueError("Declare synthetic_control or operator_reviewed_summary")
    result = evaluate_pair(read_direction(pair["a_to_b"]), read_direction(pair["b_to_a"]))
    result["declared_evidence_kind"] = pair["evidence_kind"]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summaries", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = parse_report(json.loads(args.summaries.read_text(), object_pairs_hook=unique_object))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
