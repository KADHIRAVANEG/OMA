import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

from oma.pilot_collector_phases import TRACE_NAME, TRACE_REPORT, Event, PhaseTrace
from oma.pilot_local_independent import run
from oma.pilot_local_independent_replay import replay


def test_phase_trace_caps_without_making_missing_events_inactivity(tmp_path: Path) -> None:
    trace = PhaseTrace(cap=2)
    trace.add(Event("read", "forward", 10, 20))
    trace.add(Event("record", "forward", 21, 41, 7))
    trace.add(Event("empty", "reverse", 42, 43))
    report = trace.export(tmp_path)
    assert report["events"] == 3
    assert report["retained"] == 2
    assert report["discarded"] == 1
    assert report["trace_complete"] is False
    assert report["capture_complete"] is report["service_qualified"] is False
    assert report == json.loads((tmp_path / TRACE_REPORT).read_text())
    assert (
        report["file"]["sha256"] == hashlib.sha256((tmp_path / TRACE_NAME).read_bytes()).hexdigest()
    )
    with pytest.raises(ValueError, match="already exported"):
        trace.add(Event("sleep", "", 44, 46))


def test_refuse_invalid_phase_and_cpu_bounds() -> None:
    with pytest.raises(ValueError, match="CPU"):
        Event("record", "forward", 10, 20, 11)
    with pytest.raises(ValueError, match="direction"):
        Event("sleep", "reverse", 10, 20)
    with pytest.raises(ValueError, match="only"):
        Event("read", "forward", 10, 20, 1)
    trace = PhaseTrace(2)
    trace.add(Event("empty", "forward", 1, 10))
    with pytest.raises(ValueError, match="serial"):
        trace.add(Event("empty", "reverse", 9, 11))


@pytest.mark.skipif(sys.platform != "linux", reason="Linux local acquisition")
@pytest.mark.parametrize("enabled", [False, True])
def test_trace_is_separate_from_normal_replay(tmp_path: Path, enabled: bool) -> None:
    dest = tmp_path / "fresh"
    run(dest, 15, 1448, 4000, 3500, 0, ipv4_loopback=True, phase_trace=enabled)
    result = replay(dest, 15, 1448, 4000, 3500, 0, ipv4_loopback=True)
    assert result["capture_complete"] is result["service_qualified"] is False
    if not enabled:
        assert not (dest / TRACE_NAME).exists()
        assert not (dest / TRACE_REPORT).exists()
        return
    report = json.loads((dest / TRACE_REPORT).read_text())
    assert report["capture_complete"] is report["service_qualified"] is False
    assert report["trace_complete"] and report["discarded"] == 0
    with (dest / TRACE_NAME).open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert report["retained"] == report["events"] == len(rows)
    previous = 0
    for i, row in enumerate(rows):
        start, end = int(row["before_ns"]), int(row["after_ns"])
        assert previous <= start <= end
        previous = end
        if row["phase"] == "read":
            assert rows[i + 1]["phase"] == "record"
            assert rows[i + 1]["direction"] == row["direction"]
        if row["phase"] == "record":
            assert 0 <= int(row["thread_cpu_ns"]) <= end - start
            assert rows[i - 1]["phase"] == "read"
    for direction in ("forward", "reverse"):
        for phase in ("read", "record"):
            assert (
                sum(r["phase"] == phase and r["direction"] == direction for r in rows)
                == (result["directions"][direction]["exact_retained"])
            )

        # The outer wrapper contains each corresponding raw read sample
        # to its integer microsecond rounding allowance.
        with (dest / direction / "raw-receipts.csv").open(newline="") as f:
            raw = list(csv.DictReader(f))
        reads = [r for r in rows if r["phase"] == "read" and r["direction"] == direction]
        for outer, inner in zip(reads, raw, strict=True):
            assert int(outer["before_ns"]) <= 1000 * int(inner["arrival_lo_us"]) + 999
            assert int(outer["after_ns"]) >= 1000 * int(inner["arrival_hi_us"]) - 999


def test_identical_visible_read_gap_can_have_distinct_hidden_phase_histories() -> None:
    from oma.pilot_collector_phases import summarize_interval

    # Invented time units are ns here; these are not real Linux observations.
    lo, hi = 1_010_000, 17_010_000
    history_a = (Event("record", "forward", lo, hi - 1000, 40_000),)
    history_b = (
        Event("record", "forward", lo, 1_030_000, 15_000),
        *(
            Event("empty", "reverse", 2_000_000 + i * 1_000_000, 2_010_000 + i * 1_000_000)
            for i in range(10)
        ),
    )
    history_c = (Event("record", "forward", lo, hi - 1000, 15_750_000),)
    a, b, c = (
        summarize_interval(h, lo_ns=lo, hi_ns=hi, trace_complete=True)
        for h in (history_a, history_b, history_c)
    )
    assert a["phase_overlap_ns"]["record"] == c["phase_overlap_ns"]["record"] == 15_999_000
    assert a["whole_writer_thread_cpu_ns"] == 40_000
    assert c["whole_writer_thread_cpu_ns"] == 15_750_000
    assert b["phase_overlap_ns"]["record"] == 20_000
    assert b["phase_overlap_ns"]["empty"] == 100_000
    assert b["unallocated_ns"] == 15_880_000
    with pytest.raises(ValueError, match="incomplete"):
        summarize_interval(history_b, lo_ns=lo, hi_ns=hi, trace_complete=False)
    # Clipped writer bracket has valid elapsed intersection, but unknown CPU
    # contribution; do not allocate its CPU delta by proportional duration.
    clipped = summarize_interval(
        (Event("record", "forward", 5, 15, 8),), lo_ns=10, hi_ns=20, trace_complete=True
    )
    assert clipped["phase_overlap_ns"]["record"] == 5
    assert clipped["whole_writer_thread_cpu_ns"] == 0
    assert clipped["unallocated_ns"] == 5
