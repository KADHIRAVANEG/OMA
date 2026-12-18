import pytest

from oma.pilot_deadline import SeenDelay, TimeBounds, seen_delay


@pytest.mark.parametrize(
    ("receive", "state", "bounds"),
    [
        ((995, 1000), "timely", (990, 1000)),
        ((1005, 1010), "deadline_uncertain", (1000, 1010)),
        ((1006, 1010), "late", (1001, 1010)),
        ((-8, -1), "inconsistent", (-13, -1)),
        ((-3, 0), "timely", (-8, 0)),
    ],
)
def test_seen_delay_uses_clock_envelope_and_inclusive_boundary(receive, state, bounds):
    assert seen_delay(TimeBounds(0, 5), TimeBounds(*receive), deadline_us=1000) == SeenDelay(
        state, TimeBounds(*bounds)
    )


def test_absence_requires_earliest_possible_send_and_latest_deadline_with_guard():
    from oma.pilot_deadline import absence_establishes_miss

    tx = TimeBounds(10, 15)
    for interval in (None, TimeBounds(10, 114), TimeBounds(11, 115), TimeBounds(9, 115)):
        assert not absence_establishes_miss(tx, interval, deadline_us=100, guard_us=1)
    assert absence_establishes_miss(tx, TimeBounds(10, 116), deadline_us=100, guard_us=1)
    assert absence_establishes_miss(tx, TimeBounds(10, 115), deadline_us=100, guard_us=0)


def test_clock_basis_requires_reference_plane_and_independent_calibration():
    from oma.pilot_deadline import Basis, basis_issue

    assert basis_issue(Basis("ref", "host", "sender-map"), reference_id="ref", plane="host") is None
    for basis, reason in (
        (Basis("other", "host", "same-unit"), "inconsistent_reference"),
        (Basis("ref", "wire", "wire-fit"), "inconsistent_plane"),
        (Basis("ref", "host", None), "missing_calibration"),
    ):
        assert basis_issue(basis, reference_id="ref", plane="host") == reason


def _packet(seq, lo, hi, *, ref="ref", plane="host", calibration="declared"):
    from oma.pilot_deadline import Basis, PacketStamp, Stamp

    return PacketStamp(seq, Stamp(TimeBounds(lo, hi), Basis(ref, plane, calibration)))


def test_join_keeps_unreceived_sequences_and_refuses_ambiguous_identity():
    from oma.pilot_deadline import join_population
    from oma.receiver_evidence import SequenceSpan

    expected = SequenceSpan(10, 12)
    tx = (_packet(11, 100, 100), _packet(10, 0, 0))
    rx = (_packet(10, 10, 10),)
    assert [(seq, receive is None) for seq, _, receive in join_population(expected, tx, rx)] == [
        (10, False),
        (11, True),
    ]
    with pytest.raises(ValueError, match="sender roster incomplete"):
        join_population(expected, tx[:1], rx)
    with pytest.raises(ValueError, match="duplicate receiver"):
        join_population(expected, tx, rx * 2)
    with pytest.raises(ValueError, match="outside declared"):
        join_population(expected, tx, (_packet(12, 10, 10),))


def _plan(*, count=4, max_misses=1, guard=0):
    from oma.pilot_deadline import DeadlinePlan, StreamKey
    from oma.receiver_evidence import SequenceSpan

    return DeadlinePlan(
        StreamKey("synthetic-run", "synthetic-stream", "a_to_b"),
        SequenceSpan(0, count),
        "ref",
        "host",
        1000,
        guard,
        max_misses,
    )


def test_full_deadline_assessment_keeps_missing_calibration_and_absence_separate():
    from oma.pilot_deadline import assess_packet

    plan = _plan()
    tx = _packet(0, 0, 10).stamp
    calibration_missing = _packet(0, 700, 800, calibration=None).stamp
    assert assess_packet(0, tx, calibration_missing, None, plan).state == "uncalibrated"
    assert assess_packet(0, tx, None, None, plan).state == "absent_unresolved"
    insufficient = _packet(0, 0, 1009).stamp
    assert assess_packet(0, tx, None, insufficient, plan).state == "absent_unresolved"
    sufficient = _packet(0, 0, 1010).stamp
    assert assess_packet(0, tx, None, sufficient, plan).state == "absent_with_coverage"
    wrong_plane = _packet(0, 700, 800, plane="wire").stamp
    assert assess_packet(0, tx, wrong_plane, sufficient, plan).state == "inconsistent"


def test_aggregate_distinguishes_possible_from_definite_misses():
    from dataclasses import replace

    from oma.pilot_deadline import qualify_deadline

    plan = _plan()
    tx = tuple(_packet(i, 2000 * i, 2000 * i) for i in range(4))
    rx = (
        _packet(0, 800, 800),
        _packet(1, 2800, 2800),
        _packet(2, 4950, 5050),
        _packet(3, 6950, 7050),
    )

    def call(p, rows):
        return qualify_deadline(
            p, stream=p.stream, tx=tx, rx=rows, coverage=_packet(0, 0, 7100).stamp
        )

    report = call(plan, rx)
    assert (report.verdict, report.definite_misses, report.possible_misses) == ("unresolved", 0, 2)
    assert call(replace(plan, max_misses=2), rx).verdict == "pass"
    assert call(plan, (*rx[:2], _packet(2, 5100, 5100), _packet(3, 7100, 7100))).verdict == "fail"
    assert call(plan, (*rx[:3], _packet(3, 5990, 5999))).verdict == "invalid_evidence"


def test_observations_from_another_stream_are_not_joined_by_sequence_alone():
    from dataclasses import replace

    from oma.pilot_deadline import qualify_deadline

    plan = _plan()
    with pytest.raises(ValueError, match="stream identity"):
        qualify_deadline(
            plan, stream=replace(plan.stream, direction="b_to_a"), tx=(), rx=(), coverage=None
        )


def test_a_late_retained_copy_cannot_exclude_an_unobserved_earlier_copy():
    from oma.pilot_deadline import assess_packet

    plan = _plan()
    tx = _packet(0, 0, 5).stamp
    late = _packet(0, 1010, 1010).stamp
    assert assess_packet(0, tx, late, None, plan).state == "late_receipt_unresolved"
    assert assess_packet(0, tx, late, _packet(0, 1, 1030).stamp, plan).state == (
        "late_receipt_unresolved"
    )
    assert assess_packet(0, tx, late, _packet(0, 0, 1005).stamp, plan).state == "late"
    timely = _packet(0, 800, 870).stamp
    assert assess_packet(0, tx, timely, None, plan).state == "timely"


def test_thousand_eventually_received_packets_can_still_have_unresolved_deadline_service():
    from oma.pilot_deadline import qualify_deadline

    plan = _plan(count=1000, max_misses=1)
    tx = tuple(_packet(i, i * 2000, i * 2000) for i in range(1000))
    rx = tuple(
        _packet(i, i * 2000 + 900, i * 2000 + (950 if i < 998 else 1100)) for i in range(1000)
    )
    result = qualify_deadline(plan, stream=plan.stream, tx=tx, rx=rx, coverage=None)
    assert (result.intended_packets, result.timely) == (1000, 998)
    assert (result.definite_misses, result.possible_misses, result.verdict) == (0, 2, "unresolved")


def test_exact_classifications_match_small_exhaustive_causal_time_choices():
    from itertools import combinations_with_replacement, product

    intervals = list(combinations_with_replacement(range(-2, 4), 2))
    for (a, b), (c, d), deadline in product(intervals, intervals, range(4)):
        vals = [r - s for r in range(c, d + 1) for s in range(a, b + 1) if r >= s]
        expected = "inconsistent"
        if vals:
            expected = (
                "timely"
                if max(vals) <= deadline
                else "late"
                if min(vals) > deadline
                else "deadline_uncertain"
            )
        assert (
            seen_delay(TimeBounds(a, b), TimeBounds(c, d), deadline_us=deadline).state == expected
        )
