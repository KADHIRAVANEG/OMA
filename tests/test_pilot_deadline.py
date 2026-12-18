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
