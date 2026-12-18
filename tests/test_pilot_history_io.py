"""Keep event records distinct from accepted traffic windows."""

from io import StringIO

import pytest

from oma.pilot_history import LinkEvent
from oma.pilot_history_io import read_events

HEADER = "event_id,start_us,end_us,after\n"


def test_event_log_preserves_record_order_and_unknown_state():
    data = HEADER + "rejected,11,13,copper\nreturn,14,19,fiber\ngap,20,24,unknown\n"
    assert read_events(StringIO(data)) == (
        LinkEvent("rejected", 11, 13, "copper"),
        LinkEvent("return", 14, 19, "fiber"),
        LinkEvent("gap", 20, 24, None),
    )


@pytest.mark.parametrize(
    "row,message",
    [
        ("x,0,2", "expected four fields"),
        ("x,0,2,", "must be copper, fiber or unknown"),
        ("x,2,1,copper", "start must precede"),
        ("x,x,1,copper", "event CSV row 2"),
    ],
)
def test_event_log_fails_on_incomplete_or_invalid_rows(row, message):
    with pytest.raises(ValueError, match=message):
        read_events(StringIO(HEADER + row + "\n"))
