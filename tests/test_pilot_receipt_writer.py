import io

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import PilotFrame
from oma.pilot_frame_io import normalize
from oma.pilot_receipt_writer import RawReceiptWriter
from oma.receiver_window_io import read_receipts


def test_boundaries_and_cap_preserve_distinct_reasons() -> None:
    disk = io.StringIO()
    writer = RawReceiptWriter(
        disk, capture="obs-01", direction="forward", epoch="local", max_rows=2
    )
    data = PilotFrame(77, 100, b"useful").encode()
    time = TimeBounds(10, 13)
    writer.record(time, data, boundary="one_datagram")
    writer.record(time, data, boundary="truncated")
    writer.record(time, data, boundary="unresolved")
    writer.record(time, b"x", boundary="one_datagram")
    writer.record(time, data, boundary="one_datagram")
    writer.record(time, data, boundary="one_datagram")
    report = writer.flush_and_seal()
    assert report.state == "flushed"
    assert report.observed == 6
    assert report.written == 2
    assert (
        report.truncated,
        report.unresolved,
        report.incompatible_length,
        report.over_row_limit,
    ) == (1, 1, 1, 1)
    assert report.write_failed_records == 0

    scope = {"capture": "obs-01", "direction": "forward", "epoch": "local"}
    normalized = normalize(io.StringIO(disk.getvalue()), **scope, stream_id=77, max_rows=2)
    receipts = read_receipts(io.StringIO(normalized), **scope)
    assert len(receipts) == 2
    assert "obs-01,forward,local,10,13,100,6,pass" in normalized


def test_exact_capacity_without_extra_observations_is_not_recorded_as_exclusion() -> None:
    writer = RawReceiptWriter(
        io.StringIO(), capture="obs-02", direction="reverse", epoch="local", max_rows=1
    )
    writer.record(TimeBounds(1, 1), PilotFrame(78, 4, b"test").encode(), boundary="one_datagram")
    assert writer.report().over_row_limit == 0
    assert writer.flush_and_seal().written == 1
