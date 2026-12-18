"""Keep event records distinct from accepted traffic windows."""

import hashlib
import json
from io import StringIO
from pathlib import Path

import pytest

from oma.pilot_drift import counterbalanced_timing
from oma.pilot_history import LinkEvent, count_exposures, trace_history
from oma.pilot_history_io import main, read_events
from oma.pilot_timing import read_windows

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


def test_cli_replays_history_without_claiming_a_power_ranking(tmp_path, capsys):
    windows = tmp_path / "windows.csv"
    windows.write_text("run_id,medium,start_us,end_us\na,copper,0,2\nb,fiber,10,12\n")
    events = tmp_path / "events.csv"
    events.write_text(HEADER + "switch,3,7,fiber\n")
    args = [str(windows), str(events), "--initial", "copper"]
    assert main(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["counts"]["fiber"]["switched"] == 1
    assert report["timing_csv_sha256"] == hashlib.sha256(windows.read_bytes()).hexdigest()
    assert report["events_csv_sha256"] == hashlib.sha256(events.read_bytes()).hexdigest()
    assert report["windows"][1]["settling_us"] == 3
    assert report["settling_issues"] is None
    assert report["capture_issues"] == [
        ["a", "unknown_capture_span"],
        ["b", "unknown_capture_span"],
    ]
    assert "outcome" not in report
    assert main([*args, "--copper-min-us", "1", "--fiber-min-us", "4"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["settling_issues"] == [
        ["a", "unknown_settling_time"],
        ["b", "below_settling_minimum"],
    ]


def test_cli_does_not_infer_observation_outside_declared_span(tmp_path, capsys):
    windows = tmp_path / "windows.csv"
    windows.write_text("run_id,medium,start_us,end_us\na,copper,-1,2\nb,fiber,10,12\n")
    events = tmp_path / "events.csv"
    events.write_text(HEADER + "switch,3,7,fiber\n")
    args = [str(windows), str(events), "--initial", "copper"]
    assert main([*args, "--observed-start-us", "0", "--observed-end-us", "12"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["capture_issues"] == [["a", "window_outside_capture_span"]]
    with pytest.raises(SystemExit, match="2"):
        main([*args, "--observed-start-us", "4", "--observed-end-us", "12"])
    assert "outside the observed span" in capsys.readouterr().err


def test_timing_balance_does_not_hide_rejected_attempt_transition(capsys):
    root = Path(__file__).resolve().parents[1] / "docs" / "research" / "fixtures"
    timing_path = root / "pilot-history-windows-synthetic.csv"
    with timing_path.open(newline="") as timing_stream:
        windows = read_windows(timing_stream)
    timing = counterbalanced_timing(windows, origin_us=0, first="copper")
    assert timing.delta_minutes == timing.delta_minutes_squared == 0
    events_path = root / "pilot-history-events-synthetic.csv"
    assert main([str(timing_path), str(events_path), "--initial", "copper"]) == 0
    report = json.loads(capsys.readouterr().out)
    counts = report["counts"]
    assert (counts["copper"]["switched"], counts["fiber"]["switched"]) == (2, 4)
    assert 160 * (counts["fiber"]["switched"] - counts["copper"]["switched"]) // 4 == 80
    with events_path.open(newline="") as event_stream:
        events = read_events(event_stream)
    no_rejected_attempt = tuple(
        event
        for event in events
        if event.event_id not in {"rejected-attempt-to-copper", "switch-back-before-r2"}
    )
    baseline = trace_history(windows, no_rejected_attempt, initial="copper")
    assert count_exposures(baseline, medium="fiber").switched == 3
