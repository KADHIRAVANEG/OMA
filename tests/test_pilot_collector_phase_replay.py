import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

from oma.pilot_collector_phase_replay import _bind_reads
from oma.pilot_collector_phases import TRACE_NAME, TRACE_REPORT, Event
from oma.pilot_deadline import TimeBounds
from oma.pilot_local_independent import run
from oma.pilot_local_independent_replay import replay


def test_rounded_raw_read_requires_compatible_outer_bracket() -> None:
    reads = {"forward": [TimeBounds(100, 101)], "reverse": []}
    tail = (
        Event("empty", "reverse", 102_001, 103_000),
        Event("empty", "forward", 103_001, 104_000),
        Event("empty", "reverse", 104_001, 105_000),
    )
    valid = (
        Event("read", "forward", 100_999, 101_000),
        Event("record", "forward", 101_001, 102_000, 1),
        *tail,
    )
    _bind_reads(valid, reads, collector_start_us=90, collector_end_us=110, complete=True)
    invalid = (
        Event("read", "forward", 101_000, 101_000),
        Event("record", "forward", 101_001, 102_000, 1),
        *tail,
    )
    with pytest.raises(ValueError, match="raw receipt timing"):
        _bind_reads(invalid, reads, collector_start_us=90, collector_end_us=110, complete=True)
    with pytest.raises(ValueError, match="missing raw read/record"):
        _bind_reads(valid[:1], reads, collector_start_us=90, collector_end_us=110, complete=True)
    _bind_reads(valid[:1], reads, collector_start_us=90, collector_end_us=110, complete=False)


def _rewrite(path: Path, rows: list[list[str]], manifest: dict) -> None:
    with (path / TRACE_NAME).open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    data = (path / TRACE_NAME).read_bytes()
    manifest["file"].update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    (path / TRACE_REPORT).write_text(json.dumps(manifest))


@pytest.mark.skipif(sys.platform != "linux", reason="Linux local acquisition")
def test_sidecar_replay_is_optional_and_checks_exact_read_binding(tmp_path: Path) -> None:
    path = tmp_path / "fresh"
    run(path, 20, 1448, 4000, 3500, 0, ipv4_loopback=True, phase_trace=True)

    def read(include: bool) -> dict[str, object]:
        return replay(
            path,
            20,
            1448,
            4000,
            3500,
            0,
            ipv4_loopback=True,
            include_read_gap=True,
            include_phase_trace=include,
        )

    base = read(False)
    with_phase = read(True)
    report = with_phase.pop("collector_phase_diagnostic")
    assert with_phase == base
    assert report["trace_complete"] and report["discarded"] == 0
    assert report["capture_complete"] is report["service_qualified"] is False

    manifest_path = path / TRACE_REPORT
    original = manifest_path.read_text()
    manifest_path.write_text(original.replace("{", '{"trace_complete":false,', 1))
    with pytest.raises(ValueError, match="duplicate field"):
        read(True)
    manifest_path.write_text(original)
    with (path / TRACE_NAME).open(newline="") as f:
        rows = list(csv.reader(f))
    manifest = json.loads(original)
    first = next(i for i, row in enumerate(rows) if row[0] == "read")
    # Matching counts, valid serial timing and a matching digest are not
    # enough if the accompanying writer phase is for the other socket.
    bad = [r.copy() for r in rows]
    bad[first + 1][1] = "reverse" if bad[first][1] == "forward" else "forward"
    _rewrite(path, bad, manifest)
    assert read(False) == base
    with pytest.raises(ValueError, match="matching record phase"):
        read(True)
    # Prefix retained by a capped diagnostic must not yield a partition.
    keep = first
    manifest = json.loads(original)
    manifest.update(
        capacity=keep, retained=keep, discarded=manifest["events"] - keep, trace_complete=False
    )
    _rewrite(path, rows[: keep + 1], manifest)
    cap = read(True)["collector_phase_diagnostic"]
    assert cap["trace_complete"] is False
    assert cap["discarded"] > 0
    assert cap["largest_interior_gap_phase_overlap"] is None
