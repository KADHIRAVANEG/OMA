"""Direction-specific zero-event acceptance: synthetic reviewed summaries only."""

import json
import subprocess
import sys
from dataclasses import asdict, replace

import pytest

from oma.engineering import zero_error_upper_bound
from oma.target_a_exposure import (
    EVENT_COUNTS,
    EVIDENCE_FLAGS,
    DirectionEpoch,
    direction_result,
    evaluate_pair,
    parse_report,
    plan,
)


def clean(frames: int) -> DirectionEpoch:
    return DirectionEpoch(
        tx_completed_frames=frames,
        received_candidate_frames=frames,
        good_frames=frames,
        evaluated_payload_bits=frames * 512,
        payload_mismatch_bits=0,
        bad_headers=0,
        bad_crc=0,
        sequence_gaps=0,
        reordered=0,
        uart_errors=0,
        overruns=0,
        diagnostic_faults=0,
        reset_refusals=0,
        epoch_contiguous=True,
        capture_complete=True,
        both_paused_and_drained=True,
        sequence_reconciled=True,
    )


def test_pooling_would_pass_but_both_directions_fail_individually():
    # 2930 complete frames per side = 1,500,160 bits; pooling crosses 3 million.
    side = clean(2930)
    assert zero_error_upper_bound(side.evaluated_payload_bits * 2) < 1e-6
    assert zero_error_upper_bound(side.evaluated_payload_bits) == pytest.approx(
        1.99694e-6, rel=1e-4
    )
    result = evaluate_pair(side, side)
    assert result["both_initial_screens"] is False
    assert result["a_to_b"]["initial_screen"] is False
    assert result["b_to_a"]["initial_screen"] is False


def test_individual_complete_frame_boundaries_and_unbalanced_pair():
    small, enough = clean(5859), clean(5860)
    assert direction_result(small)["initial_screen"] is False
    assert direction_result(enough)["initial_screen"] is True
    assert evaluate_pair(enough, small)["both_initial_screens"] is False
    assert evaluate_pair(small, enough)["both_initial_screens"] is False
    assert evaluate_pair(enough, enough)["both_initial_screens"] is True


def test_stretch_requires_each_direction_and_not_just_one_hour():
    short, enough = clean(5_851_562), clean(5_851_563)
    assert direction_result(short)["stretch_screen"] is False
    assert direction_result(enough)["stretch_screen"] is True
    assert evaluate_pair(enough, short)["both_stretch_screens"] is False
    assert evaluate_pair(enough, enough)["both_stretch_screens"] is True
    one_hour = clean(3600 * 250000 // (74 * 10))
    bound = direction_result(one_hour)
    assert bound["conditional_upper_95"] == pytest.approx(4.81e-9, rel=0.002)
    assert bound["stretch_screen"] is False
    assert bound["conditional_upper_97_5"] > bound["conditional_upper_95"]


def test_plan_is_per_direction_and_rounds_to_full_frames():
    assert plan(3_000_000)["complete_frames_per_direction"] == 5860
    stretch = plan(2_996_000_000)
    assert stretch["complete_frames_per_direction"] == 5_851_563
    assert stretch["rounded_payload_bits_per_direction"] == 2_996_000_256
    assert stretch["ideal_serialization_seconds_per_direction"] == pytest.approx(
        5_851_563 * (74 * 10) / 250000
    )


@pytest.mark.parametrize("event", EVENT_COUNTS)
def test_each_observed_event_withholds_even_a_large_denominator(event):
    damaged = replace(clean(6_000_000), **{event: 1})
    result = direction_result(damaged)
    assert result["conditional_upper_95"] is None
    assert result["conditional_upper_97_5"] is None
    assert result["initial_screen"] is False and result["stretch_screen"] is False
    assert event in result["withheld_reasons"]


@pytest.mark.parametrize("flag", EVIDENCE_FLAGS)
def test_each_missing_evidence_condition_withholds(flag):
    incomplete = replace(clean(6_000_000), **{flag: False})
    assert direction_result(incomplete)["conditional_upper_95"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"tx_completed_frames": 5999},
        {"received_candidate_frames": 6001},
        {"good_frames": 5999},
        {"evaluated_payload_bits": 6000 * 512 - 1},
    ],
)
def test_no_errors_is_not_enough_without_exact_count_reconciliation(change):
    result = direction_result(replace(clean(6000), **change))
    assert result["conditional_upper_95"] is None
    assert result["initial_screen"] is False


def test_missing_direction_or_zero_sample_cannot_pass():
    assert evaluate_pair(clean(6_000_000), None)["both_stretch_screens"] is False
    assert evaluate_pair(None, clean(6_000_000))["both_initial_screens"] is False
    assert direction_result(clean(0))["conditional_upper_95"] is None


@pytest.mark.parametrize(
    "field,value",
    [("good_frames", True), ("good_frames", -1), ("good_frames", 1.5), ("capture_complete", 1)],
)
def test_malformed_input_rejected(field, value):
    direction = asdict(clean(5860))
    direction[field] = value
    with pytest.raises(ValueError):
        parse_report({"evidence_kind": "synthetic_control", "a_to_b": direction, "b_to_a": None})


def test_cli_preserves_direction_identity_and_does_not_claim_physical_validation(tmp_path):
    source, output = tmp_path / "epoch.json", tmp_path / "report.json"
    source.write_text(
        json.dumps(
            {"evidence_kind": "synthetic_control", "a_to_b": asdict(clean(5860)), "b_to_a": None}
        )
    )
    subprocess.run(
        [sys.executable, "-m", "oma.target_a_exposure", str(source), "--output", str(output)],
        check=True,
    )
    result = json.loads(output.read_text())
    assert result["a_to_b"]["initial_screen"] is True
    assert result["b_to_a"]["eligible_payload_bits"] is None
    assert result["both_initial_screens"] is False
    assert result["physical_validation"] is False
    assert result["declared_evidence_kind"] == "synthetic_control"


def test_exact_schema_and_duplicate_key_fail_closed(tmp_path):
    with pytest.raises(ValueError):
        parse_report({"bits": 3_000_000})
    with pytest.raises(ValueError):
        parse_report(
            {"evidence_kind": "synthetic_control", "a_to_b": {"good_frames": 6000}, "b_to_a": None}
        )
    source, output = tmp_path / "duplicate.json", tmp_path / "report.json"
    source.write_text(
        '{"evidence_kind":"synthetic_control","a_to_b":null,"a_to_b":null,"b_to_a":null}'
    )
    process = subprocess.run(
        [sys.executable, "-m", "oma.target_a_exposure", str(source), "--output", str(output)],
        capture_output=True,
    )
    assert process.returncode != 0 and not output.exists()


def test_an_unlabelled_or_unknown_input_kind_is_rejected():
    with pytest.raises(ValueError):
        parse_report({"evidence_kind": "measured", "a_to_b": None, "b_to_a": None})


@pytest.mark.parametrize(
    ("kind", "individual_frames", "joint_frames", "target"),
    [
        ("initial", 5860, 7205, 1e-6),
        ("stretch", 5_851_563, 7_204_843, 1e-9),
    ],
)
def test_joint_confidence_is_not_and_of_individual_95_percent_screens(
    kind, individual_frames, joint_frames, target
):
    # The minimum whole-frame inputs to the two screens differ.
    individual = clean(individual_frames)
    below_joint = clean(joint_frames - 1)
    joint = clean(joint_frames)
    pair_key = f"simultaneous_95_{kind}_screen"
    marginal_key = f"both_{kind}_screens"
    marginal_pair = evaluate_pair(individual, individual)
    assert marginal_pair[marginal_key] is True
    assert marginal_pair[pair_key] is False
    assert direction_result(below_joint)["conditional_upper_97_5"] > target
    assert direction_result(joint)["conditional_upper_97_5"] <= target
    assert evaluate_pair(joint, below_joint)[pair_key] is False
    assert evaluate_pair(below_joint, joint)[pair_key] is False
    assert evaluate_pair(joint, None)[pair_key] is False
    assert evaluate_pair(joint, replace(joint, bad_crc=1))[pair_key] is False
    result = evaluate_pair(joint, joint)
    assert result[pair_key] is True
    assert result["physical_validation"] is False
    assert (
        result["planning_only"][f"simultaneous_95_{kind}"]["complete_frames_per_direction"]
        == joint_frames
    )
