import hashlib
import json
import sys
from pathlib import Path

import pytest

from oma.pilot_local_independent import REPORT, run
from oma.pilot_local_independent_replay import _offers, replay
from oma.pilot_offer_schedule import OfferSchedule

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux local acquisition")


def test_reconcile_fresh_files_and_refuse_report_plan_change(tmp_path: Path) -> None:
    dest = tmp_path / "fresh"
    run(dest, 12, 64, 2000, 1500, 24000)
    result = replay(dest, 12, 64, 2000, 1500, 24000)
    assert result["capture_complete"] is result["service_qualified"] is False
    with pytest.raises(ValueError, match="scope"):
        replay(dest, 12, 64, 2000, 1500, 0)
    with pytest.raises(ValueError, match="relative plan"):
        replay(dest, 13, 64, 2000, 1500, 24000)
    offers = dest / "forward" / "offer-outcomes.csv"
    data = offers.read_bytes()
    offers.write_bytes(data + b"\n")
    with pytest.raises(ValueError, match="manifest mismatch"):
        replay(dest, 12, 64, 2000, 1500, 24000)


def test_rehashed_truncated_roster_still_refused(tmp_path: Path) -> None:
    dest = tmp_path / "incomplete"
    run(dest, 12, 64, 2000, 1500, 0)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    offers = dest / "reverse" / "offer-outcomes.csv"
    lines = offers.read_bytes().splitlines(keepends=True)
    data = b"".join(lines[:-1])
    offers.write_bytes(data)
    record = report["directions"]["reverse"]["offers"]
    record.update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="incomplete offer roster"):
        replay(dest, 12, 64, 2000, 1500, 0)


def test_incorrect_decision_cannot_be_relabelled_as_attempt() -> None:
    plan = OfferSchedule(0, 2000, 1000, 500)
    header = "sequence,due_us,before_us,after_us,outcome,returned_octets\n"
    assert _offers(header + "0,0,501,,skipped_late,\n1,1000,1100,1102,would_block,\n", plan, 64)[
        0
    ] == {"returned": 0, "would_block": 1, "skipped_late": 1}
    with pytest.raises(ValueError, match="decision policy"):
        _offers(header + "0,0,501,502,would_block,\n1,1000,1100,1102,would_block,\n", plan, 64)


@pytest.mark.parametrize("pause_us", [0, 100_000])
def test_ipv4_return_and_retention_are_separate(tmp_path: Path, pause_us: int) -> None:
    dest = tmp_path / "ipv4"
    run(dest, 50, 1448, 2000, 1500, pause_us, ipv4_loopback=True)
    result = replay(dest, 50, 1448, 2000, 1500, pause_us, ipv4_loopback=True)
    assert result["classification"] == "reconciled_ipv4_loopback_files_only"
    assert result["capture_complete"] is result["service_qualified"] is False
    for direction in ("forward", "reverse"):
        entry = result["directions"][direction]
        assert sum(entry["outcomes"].values()) == 50
        assert (
            entry["exact_retained"] + entry["returned_without_exact_receipt"]
            == entry["outcomes"]["returned"]
        )
        assert entry["exact_retained_useful_bits"] == entry["exact_retained"] * 1448 * 8
    with pytest.raises(ValueError, match="scope"):
        replay(dest, 50, 1448, 2000, 1500, pause_us)


def test_ipv4_missing_rows_are_not_promoted_to_delivery(tmp_path: Path) -> None:
    dest = tmp_path / "ipv4"
    run(dest, 12, 64, 4000, 3500, 0, ipv4_loopback=True)
    before = replay(dest, 12, 64, 4000, 3500, 0, ipv4_loopback=True)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    # An empty retained file is consistent with a missing acquisition history.
    # A locally recomputed digest cannot prove capture completeness or delivery.
    raw_path = dest / "forward" / "raw-receipts.csv"
    header = raw_path.read_bytes().splitlines(keepends=True)[0]
    raw_path.write_bytes(header)
    entry = report["directions"]["forward"]
    entry["raw"].update(size_bytes=len(header), sha256=hashlib.sha256(header).hexdigest())
    entry["writer"].update(observed=0, written=0)
    report_path.write_text(json.dumps(report))
    after = replay(dest, 12, 64, 4000, 3500, 0, ipv4_loopback=True)
    assert after["directions"]["forward"]["exact_retained"] == 0
    assert (
        after["directions"]["forward"]["returned_without_exact_receipt"]
        == before["directions"]["forward"]["outcomes"]["returned"]
    )
    assert after["capture_complete"] is after["service_qualified"] is False


def test_ipv4_replay_rejects_unreconciled_writer(tmp_path: Path) -> None:
    dest = tmp_path / "ipv4"
    run(dest, 4, 64, 4000, 3500, 0, ipv4_loopback=True)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    report["directions"]["forward"]["writer"]["truncated"] += 1
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="writer report"):
        replay(dest, 4, 64, 4000, 3500, 0, ipv4_loopback=True)


def test_rehashed_last_offer_after_collector_end_rejected(tmp_path: Path) -> None:
    import csv
    from dataclasses import asdict

    from oma.pilot_offer_schedule import audit

    dest = tmp_path / "impossible"
    run(dest, 8, 64, 5000, 4500, 0, ipv4_loopback=True)
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    path = dest / "reverse" / "offer-outcomes.csv"
    with path.open(newline="") as f:
        rows = list(csv.reader(f))
    row = rows[-1]
    # Works even if a busy scheduler skipped the last decision.
    end = report["collector_read_loop_us"][1]
    row[2 if row[4] == "skipped_late" else 3] = str(end + 1_000_000)
    with path.open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    data = path.read_bytes()
    leg = report["directions"]["reverse"]
    leg["offers"].update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    plan = OfferSchedule(**report["plan"])
    _, _, attempts, _ = _offers(data.decode(), plan, 64)
    leg["schedule"] = asdict(audit(plan, attempts, collection_complete=True))
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="collector drained before"):
        replay(dest, 8, 64, 5000, 4500, 0, ipv4_loopback=True)


def test_serial_chronology_checks_cross_direction_with_quantization():
    from oma.pilot_local_independent_replay import Decision, _serial_chronology

    # A ceil=101 can precede floor=100; this overlap isn't proof of contradiction.
    _serial_chronology(
        ((Decision(100, 101), Decision(200, None)), (Decision(100, 102), Decision(200, 201))),
        collector_end_us=201,
    )
    with pytest.raises(ValueError, match="serial sender"):
        _serial_chronology(((Decision(100, 102),), (Decision(100, 103),)), collector_end_us=103)
    with pytest.raises(ValueError, match="serial sender"):
        _serial_chronology(((Decision(100, None),), (Decision(99, None),)), collector_end_us=101)


def test_serial_receipt_chronology_checks_floor_ceil_overlap():
    from oma.pilot_deadline import TimeBounds
    from oma.pilot_local_independent_replay import _receipt_order

    _receipt_order(TimeBounds(100, 101), TimeBounds(100, 102))
    with pytest.raises(ValueError, match="serial collector"):
        _receipt_order(TimeBounds(100, 102), TimeBounds(100, 103))
    with pytest.raises(ValueError, match="serial collector"):
        _receipt_order(TimeBounds(100, 101), TimeBounds(99, 100))


def test_strict_json_manifest_rejects_duplicate_conflicting_flags(tmp_path: Path) -> None:
    dest = tmp_path / "duplicate"
    run(dest, 4, 64, 4000, 3500, 0)
    report_path = dest / REPORT
    original = report_path.read_text()
    report_path.write_text(original.replace("{", '{"service_qualified":true,', 1))
    with pytest.raises(ValueError, match="duplicate field"):
        replay(dest, 4, 64, 4000, 3500, 0)
    report_path.write_text(original.replace('"stream_id":', '"stream_id":NaN,"stream_id":', 1))
    with pytest.raises(ValueError, match="finite JSON"):
        replay(dest, 4, 64, 4000, 3500, 0)


def test_typed_manifest_counts_flags_and_buffers(tmp_path: Path) -> None:
    dest = tmp_path / "wrong-types"
    run(dest, 4, 64, 4000, 3500, 0)
    report_path = dest / REPORT
    original = report_path.read_text()
    for key, value, match in [
        ("pause", False, "scope"),
        ("stream", 101.0, "wrong stream"),
        ("counter", False, "writer report"),
        ("schedule", 1, "offer audit"),
        ("buffer", False, "send buffer"),
        ("extra", None, "invalid report fields"),
    ]:
        obj = json.loads(original)
        forward = obj["directions"]["forward"]
        if key == "pause":
            obj["planned_pause_us"] = value
        elif key == "stream":
            forward["stream_id"] = float(forward["stream_id"])
        elif key == "counter":
            forward["writer"]["truncated"] = value
        elif key == "schedule":
            forward["schedule"]["collection_complete"] = value
        elif key == "buffer":
            forward["send_buffer_bytes"] = value
        else:
            obj["extra"] = value
        report_path.write_text(json.dumps(obj))
        with pytest.raises(ValueError, match=match):
            replay(dest, 4, 64, 4000, 3500, 0)
    report_path.write_text(original)
    assert replay(dest, 4, 64, 4000, 3500, 0)["service_qualified"] is False


def test_largest_retained_gap_joins_both_directions_and_overlaps() -> None:
    from oma.pilot_deadline import TimeBounds
    from oma.pilot_local_independent_replay import _largest_retained_gap

    assert _largest_retained_gap([]) is None
    assert _largest_retained_gap([TimeBounds(10, 20)]) is None
    assert _largest_retained_gap([TimeBounds(10, 20), TimeBounds(20, 21)]) is None
    # A nested envelope must not move the union's right boundary backwards.
    assert _largest_retained_gap(
        [TimeBounds(25, 30), TimeBounds(10, 20), TimeBounds(11, 12), TimeBounds(15, 22)]
    ) == TimeBounds(22, 25)
    # Equal gaps use the earliest independently of file order.
    assert _largest_retained_gap(
        [TimeBounds(30, 35), TimeBounds(10, 15), TimeBounds(20, 25)]
    ) == TimeBounds(15, 20)


def test_gap_counts_only_wholly_interior_returns() -> None:
    from oma.pilot_deadline import TimeBounds
    from oma.pilot_local_independent_replay import _gap_returns

    returned = {
        0: TimeBounds(9, 12),
        1: TimeBounds(10, 12),
        2: TimeBounds(11, 12),
        3: TimeBounds(13, 17),
        4: TimeBounds(19, 20),
        5: TimeBounds(20, 23),
    }
    assert _gap_returns(TimeBounds(10, 20), returned, {0, 2, 4}) == {
        "returned_calls": 2,
        "eventually_retained": 1,
        "without_exact_receipt": 1,
    }


def test_optional_read_gap_preserves_unmodified_replay(tmp_path: Path) -> None:
    from oma.pilot_deadline import TimeBounds

    dest = tmp_path / "fresh"
    run(dest, 15, 64, 4000, 3500, 0, ipv4_loopback=True)
    base = replay(dest, 15, 64, 4000, 3500, 0, ipv4_loopback=True)
    extra = replay(dest, 15, 64, 4000, 3500, 0, ipv4_loopback=True, include_read_gap=True)
    gap = extra.pop("largest_interior_retained_read_gap")
    assert extra == base
    assert extra["capture_complete"] is extra["service_qualified"] is False
    if gap is not None:
        # Read the actual two CSVs independently, merge envelopes by a
        # per-microsecond occupancy oracle (this small test's finite window).
        import csv

        intervals = []
        for d in ("forward", "reverse"):
            with (dest / d / "raw-receipts.csv").open(newline="") as f:
                intervals.extend(
                    TimeBounds(int(row["arrival_lo_us"]), int(row["arrival_hi_us"]))
                    for row in csv.DictReader(f)
                )
        occupied = sorted({t for r in intervals for t in range(r.lo, r.hi + 1)})
        left, right = max(
            zip(occupied[:-1], occupied[1:], strict=True), key=lambda pair: pair[1] - pair[0]
        )
        assert gap["between_envelopes_us"] == [left, right]
        assert gap["separation_us"] == right - left
        for side in gap["directions"].values():
            assert (
                side["returned_calls"]
                == side["eventually_retained"] + side["without_exact_receipt"]
            )


def test_joint_read_order_allows_rounding_but_rejects_multi_us_overlap() -> None:
    from oma.pilot_deadline import TimeBounds
    from oma.pilot_local_independent_replay import _joint_receipt_order

    _joint_receipt_order([TimeBounds(100, 103), TimeBounds(100, 101), TimeBounds(103, 105)])
    _joint_receipt_order([TimeBounds(100, 101)] * 4)
    with pytest.raises(ValueError, match="serial collector"):
        _joint_receipt_order([TimeBounds(100, 102), TimeBounds(100, 102)])
    with pytest.raises(ValueError, match="serial collector"):
        _joint_receipt_order([TimeBounds(100, 110), TimeBounds(105, 108)])


def test_rehashed_cross_direction_overlap_rejected_without_optional_trace(tmp_path: Path) -> None:
    import csv

    dest = tmp_path / "overlap"
    # One queued datagram per direction, and a generous independent schedule.
    run(dest, 1, 64, 100_000, 99_999, 100_000, ipv4_loopback=True)
    before = replay(dest, 1, 64, 100_000, 99_999, 100_000, ipv4_loopback=True)
    assert all(v["exact_retained"] == 1 for v in before["directions"].values())
    report_path = dest / REPORT
    report = json.loads(report_path.read_text())
    lo, hi = report["collector_read_loop_us"]
    assert hi > lo + 1
    for direction in ("forward", "reverse"):
        path = dest / direction / "raw-receipts.csv"
        with path.open(newline="") as f:
            rows = list(csv.reader(f))
        assert len(rows) == 2
        # Each per-direction file is locally self-consistent, and its lone
        # receive bracket spans the entire observed collector interval.
        # Two such long reads cannot have occurred on the same thread.
        rows[1][3:5] = [str(lo), str(hi)]
        with path.open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        data = path.read_bytes()
        report["directions"][direction]["raw"].update(
            size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest()
        )
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="serial collector"):
        replay(dest, 1, 64, 100_000, 99_999, 100_000, ipv4_loopback=True)
