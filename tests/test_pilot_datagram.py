from dataclasses import replace

import pytest

from oma.pilot_datagram import Message, Plan, Profile, Receive, check, incomplete, receipt, split

PROFILE = Profile("capture1", "socket1", "flow1", "ab", "on", 8)
ROW = Receive("r1", PROFILE, 160, 160, False, False, 64)


def test_declare_socket_mode_and_received_byte_evidence() -> None:
    with pytest.raises(ValueError, match="identified"):
        replace(PROFILE, socket="")
    with pytest.raises(ValueError, match="stride"):
        replace(ROW, stride_bytes=0)
    with pytest.raises(ValueError, match="integer"):
        replace(ROW, copied_bytes=True)
    with pytest.raises(ValueError, match="boolean"):
        replace(ROW, control_truncated=0)  # type: ignore[arg-type]


def test_plausible_short_tail_is_not_complete_payload() -> None:
    assert incomplete(ROW) is None
    assert incomplete(replace(ROW, copied_bytes=96)) == "incomplete_payload"
    assert (
        incomplete(replace(ROW, reported_bytes=96, copied_bytes=96, payload_truncated=True))
        == "incomplete_payload"
    )
    assert incomplete(replace(ROW, control_truncated=True)) == "incomplete_control"
    assert incomplete(replace(ROW, control_truncated=None)) == "missing_truncation_evidence"
    assert (
        incomplete(replace(ROW, profile=replace(PROFILE, gro="off"))) == "inconsistent_socket_mode"
    )
    assert (
        incomplete(replace(ROW, profile=replace(PROFILE, gro="unknown"))) == "unknown_socket_mode"
    )


def test_segments_keep_tail_and_complete_single_record() -> None:
    assert split(ROW).lengths == (64, 64, 32)
    single = replace(ROW, copied_bytes=32, reported_bytes=32, stride_bytes=None)
    assert split(single).lengths == (32,)
    assert split(replace(ROW, copied_bytes=128, reported_bytes=128)).lengths == (64, 64)
    assert (
        split(replace(ROW, copied_bytes=129, reported_bytes=129)).issue
        == "outside_test_payload_profile"
    )
    assert (
        split(replace(ROW, copied_bytes=4160, reported_bytes=4160)).issue
        == "unsupported_aggregate_shape"
    )


PLAN = Plan(PROFILE, ((1, 64), (2, 64), (3, 32)))


def test_stream_identity_and_manifest_are_frozen() -> None:
    Message(ROW, (1, 2, 3)).require_profile(PLAN)
    with pytest.raises(ValueError, match="unique"):
        replace(PLAN, sent=((1, 64), (1, 32)))
    with pytest.raises(ValueError, match="another capture"):
        Message(replace(ROW, profile=replace(PROFILE, flow="other-flow")), (1,)).require_profile(
            PLAN
        )


def test_lengths_alone_never_become_delivered_useful_bytes() -> None:
    assert check(PLAN, Message(ROW, None)).issue == "unbound_datagram_identities"
    assert check(PLAN, Message(ROW, (1, 2))).issue == "unbound_datagram_identities"
    assert check(PLAN, Message(ROW, (1, 2, 2))).issue == "planned_payload_mismatch"
    assert check(PLAN, Message(ROW, (1, 2, 3))).useful == ((1, 56), (2, 56), (3, 24))


def test_duplicates_and_unqualified_records_are_accounted_differently() -> None:
    duplicate = replace(ROW, witness="r2", copied_bytes=64, reported_bytes=64, stride_bytes=None)
    bad = replace(ROW, witness="r3", control_truncated=True)
    out = receipt(
        PLAN,
        (Message(ROW, (1, 2, 3)), Message(duplicate, (1,)), Message(bad, None)),
        collection_complete=True,
    )
    assert (out.accepted_observations, out.verified_datagrams) == (2, 4)
    assert (out.verified_unique_datagrams, out.verified_useful_bytes, out.duplicate_datagrams) == (
        3,
        136,
        1,
    )
    assert out.unresolved == (("r3", "incomplete_control"),)
    assert out.coverage == "unresolved"
    assert receipt(PLAN, (), collection_complete=False).coverage == "unresolved"
    with pytest.raises(ValueError, match="identity"):
        receipt(PLAN, (Message(ROW, None), Message(ROW, None)), collection_complete=True)


def test_grouping_changes_observation_counts_not_datagram_receipt() -> None:
    aggregated = receipt(PLAN, (Message(ROW, (1, 2, 3)),), collection_complete=True)
    singles = tuple(
        Message(
            replace(ROW, witness=str(seq), copied_bytes=n, reported_bytes=n, stride_bytes=None),
            (seq,),
        )
        for seq, n in PLAN.sent
    )
    separately = receipt(PLAN, singles, collection_complete=True)
    assert separately.accepted_observations == 3
    assert aggregated.accepted_observations == 1
    assert aggregated.verified_datagrams == separately.verified_datagrams == 3
    assert aggregated.verified_useful_bytes == separately.verified_useful_bytes == 136
    assert not hasattr(aggregated, "timestamps")
