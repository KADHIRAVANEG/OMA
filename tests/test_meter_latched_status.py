from dataclasses import replace

import pytest

from oma.meter_coverage import MeterInterval
from oma.meter_latched_status import (
    WT310E_ELEMENT1_CURRENT_PEAK_OVER,
    IssuedRead,
    Witness,
    assess,
    bracket_exclusions,
    ledger_exclusions,
    mask_seen,
    target_event_excluded,
)


def test_readiness_bit_does_not_replace_full_reply():
    flag = WT310E_ELEMENT1_CURRENT_PEAK_OVER
    assert flag == 256
    assert not mask_seen(1, flag)
    assert mask_seen(257, flag)
    with pytest.raises(ValueError, match="raw integer"):
        mask_seen(True, flag)


def test_lost_reply_is_not_a_retained_zero():
    assert IssuedRead("q", "logger", 1, 2, None).raw is None
    assert IssuedRead("q", "logger", 1, 2, 0).raw == 0
    with pytest.raises(ValueError, match="retained integer"):
        IssuedRead("q", "logger", 1, 2, False)


def test_ledger_does_not_merge_duplicate_ids_or_competing_readers():
    rows = IssuedRead("x", "logger", 1, 3, 0), IssuedRead("x", "other", 2, 4, 0)
    assert ledger_exclusions(rows, "logger") == (
        "duplicate_issued_read",
        "reader_identity_conflict",
        "reads_not_strictly_ordered_and_serialized",
    )


def witness():
    return Witness("WT310E", "element1", "epoch", "logger", 256, True, True, True)


def test_bracket_uses_worst_case_read_execution_time():
    w = MeterInterval(10, 90)
    assert bracket_exclusions(
        w, (IssuedRead("b", "logger", 9, 11, 0), IssuedRead("e", "logger", 90, 92, 0))
    )
    assert bracket_exclusions(
        w, (IssuedRead("b", "logger", 7, 8, 0), IssuedRead("e", "logger", 89, 92, 0))
    )
    assert not bracket_exclusions(
        w, (IssuedRead("b", "logger", 7, 8, 0), IssuedRead("e", "logger", 90, 92, 0))
    )


def test_later_zero_cannot_repair_an_issued_read_with_lost_reply():
    w = MeterInterval(10, 90)
    first, last = IssuedRead("b", "logger", 5, 6, 0), IssuedRead("e", "logger", 90, 92, 0)
    middle = IssuedRead("m", "logger", 50, 52, None)
    assert assess(w, (first, middle, last), witness()).status == "unknown"
    assert assess(w, (first, last), witness()).status == "no_event_in_qualified_history"
    assert assess(w, (first, replace(middle, raw=257), last), witness()).flagged_reads == ("m",)


def test_flag_time_can_only_be_localized_to_its_whole_read_bracket():
    w = MeterInterval(10, 90)
    begin = IssuedRead("begin", "logger", 5, 6, 0)
    known = IssuedRead("known", "logger", 20, 21, 0)
    positive = IssuedRead("flag", "logger", 50, 51, 256)
    late = IssuedRead("late", "logger", 90, 92, 0)
    assert assess(w, (begin, positive, late), witness()).definite_in_window == ()
    assert assess(w, (begin, known, positive, late), witness()).definite_in_window == ("flag",)
    assert (
        assess(w, (begin, replace(known, raw=None), positive, late), witness()).definite_in_window
        == ()
    )


def test_only_a_qualified_history_can_exclude_the_declared_flag():
    w = MeterInterval(10, 90)
    begin = IssuedRead("start", "logger", 5, 6, 0)
    middle = IssuedRead("middle", "logger", 20, 21, 0)
    over = IssuedRead("over", "logger", 50, 51, 256)
    end = IssuedRead("end", "logger", 90, 91, 0)
    assert target_event_excluded(assess(w, (begin, end), witness())) is True
    assert target_event_excluded(assess(w, (begin, over, end), witness())) is None
    assert target_event_excluded(assess(w, (begin, middle, over, end), witness())) is False
    assert (
        target_event_excluded(
            assess(w, (begin, end), replace(witness(), activation_filter_verified=None))
        )
        is None
    )
