import pytest

from oma.pilot_deadline import TimeBounds
from oma.pilot_offer_schedule import AttemptTime, OfferSchedule, audit, synthetic_stall


def test_stall_population_is_not_shrunk() -> None:
    report = synthetic_stall()
    assert report["independent_pause_arrivals"] == 40
    assert report["illustrative_queue_refused"] == 24
    assert report["coupled"]["planned"] == 1000
    assert report["coupled"]["definitely_attempted_in_window"] == 960
    assert report["coupled"]["on_time"] == 400
    assert report["catch_up"]["definitely_attempted_in_window"] == 1000
    assert report["catch_up"]["on_time"] == 960
    assert report["catch_up"]["schedule_demonstrated"] is False
    assert report["independent"]["schedule_demonstrated"] is True
    assert report["service_qualified"] is False


def test_uncertainty_and_last_window_boundary() -> None:
    plan = OfferSchedule(10, 25, 10, 6, 100)
    result = audit(
        plan,
        (AttemptTime(100, TimeBounds(10, 16)), AttemptTime(101, TimeBounds(24, 25))),
        collection_complete=True,
    )
    assert result.planned == 2
    assert (result.on_time, result.unresolved_time) == (1, 1)
    assert (result.definitely_attempted_in_window, result.possibly_attempted_in_window) == (1, 2)
    assert not result.schedule_demonstrated


def test_missing_observation_not_assumed_a_failed_send() -> None:
    plan = OfferSchedule(0, 20, 10, 0)
    result = audit(plan, (AttemptTime(0, TimeBounds(0, 0)),), collection_complete=False)
    assert result.missing_witnesses == 1
    assert result.observed_attempts == result.on_time == 1
    assert not result.schedule_demonstrated


def test_duplicate_out_of_roster_rejected() -> None:
    plan = OfferSchedule(0, 20, 10, 0)
    row = AttemptTime(0, TimeBounds(0, 0))
    with pytest.raises(ValueError, match="duplicate"):
        audit(plan, (row, row), collection_complete=True)
    with pytest.raises(ValueError, match="outside"):
        audit(plan, (AttemptTime(2, TimeBounds(20, 20)),), collection_complete=True)


@pytest.mark.parametrize("params", [(0, 0, 1, 0), (0, 20, 0, 0), (0, 20, 10, 10)])
def test_invalid_plan(params: tuple[int, int, int, int]) -> None:
    with pytest.raises(ValueError):
        OfferSchedule(*params)
