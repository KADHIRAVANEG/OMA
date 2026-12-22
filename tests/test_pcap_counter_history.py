"""Offline counter histories and synthetic shutdown boundary examples."""

import pytest

from oma.pcap_counter_history import CounterMode, Sample, drop_count

SCOPE = "collector-1/handle-2/epoch-3"


def samples(mode: CounterMode, values: tuple[int | None, ...]) -> tuple[Sample, ...]:
    return tuple(Sample(i * 10, SCOPE, mode, value) for i, value in enumerate(values))


@pytest.mark.parametrize("mode, values", [("read_reset", (9, 7, 0)), ("cumulative", (9, 16, 16))])
def test_distinct_counter_modes_reconcile_to_seven(
    mode: CounterMode, values: tuple[int, ...]
) -> None:
    assert drop_count(0, 20, samples(mode, values), scope=SCOPE, history_witnessed=True) == 7


@pytest.mark.parametrize(
    "rows,witness",
    [
        (samples("read_reset", (0, None, 0)), True),
        (samples("read_reset", (0, 0, 0)), None),
        (samples("cumulative", (10, 5, 12)), True),
        (samples("cumulative", (0, 0, 0))[:-1], True),
        ((Sample(0, SCOPE, "read_reset", 0), Sample(20, SCOPE, "cumulative", 0)), True),
        ((Sample(0, SCOPE, "read_reset", 0), Sample(20, "new-handle", "read_reset", 0)), True),
    ],
)
def test_missing_or_conflicting_history_does_not_support_zero(
    rows: tuple[Sample, ...], witness: bool | None
) -> None:
    assert drop_count(0, 20, rows, scope=SCOPE, history_witnessed=witness) is None


def test_zero_drops_cannot_imply_that_buffered_tail_reached_writer() -> None:
    accepted = ((100, 10), (101, 20), (102, 30), (103, 39))
    zero = (Sample(10, SCOPE, "cumulative", 0), Sample(40, SCOPE, "cumulative", 0))
    assert drop_count(10, 40, zero, scope=SCOPE, history_witnessed=True) == 0
    first_flush = accepted[:3]
    final_drain = (*accepted, (104, 40))
    assert {seq for seq, _ in accepted} - {seq for seq, _ in first_flush} == {103}
    assert tuple(row for row in final_drain if 10 <= row[1] < 40) == accepted
