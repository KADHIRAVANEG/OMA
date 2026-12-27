"""Reopen a bounded local independent-offer run and reconcile retained evidence."""

import argparse
import csv
import io
import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

from oma import target_b_rxq
from oma.pilot_collector_phase_replay import replay_phase_trace
from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import FRAME_OVERHEAD, MAX_USEFUL_OCTETS
from oma.pilot_frame_io import iter_raw_receipts
from oma.pilot_local_independent import (
    CAPTURE,
    COLUMNS,
    IPV4_CAPTURE,
    IPV4_CLASSIFICATION,
    MAX_COUNT,
    MAX_DURATION_US,
    REPORT,
    UNIX_CLASSIFICATION,
)
from oma.pilot_local_stream import DIRECTIONS, EPOCH, STREAMS
from oma.pilot_offer_schedule import AttemptTime, OfferSchedule, audit
from oma.strict_json import decode_json

# Larger than the maximum local 400 * 1472 byte hex export plus metadata.
FILE_CAP = 2_000_000


def _read(path: Path) -> bytes:
    with path.open("rb") as source:
        data = source.read(FILE_CAP + 1)
    if len(data) > FILE_CAP:
        raise ValueError("local evidence exceeds replay cap")
    return data


def _same_json(value: object, expected: object) -> bool:
    """JSON equality with exact scalar types, including bool versus int."""
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict) and isinstance(value, dict):
        return value.keys() == expected.keys() and all(
            _same_json(value[k], expected[k]) for k in expected
        )
    if isinstance(expected, list) and isinstance(value, list):
        return len(value) == len(expected) and all(
            _same_json(a, b) for a, b in zip(value, expected, strict=True)
        )
    return bool(value == expected)


def _object(value: object, keys: set[str], context: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError(f"invalid {context} fields")
    return value


def _verified(path: Path, record: object) -> str:
    data = _read(path)
    if not _same_json(
        record,
        {
            "name": path.name,
            "size_bytes": len(data),
            "sha256": sha256(data).hexdigest(),
        },
    ):
        raise ValueError(f"file manifest mismatch: {path.name}")
    return data.decode("utf-8")


@dataclass(frozen=True)
class Decision:
    """Floor of the ordered sender decision; ceil of return if attempted."""

    before_us: int
    after_us: int | None


def _serial_chronology(
    ledgers: tuple[tuple[Decision, ...], tuple[Decision, ...]], *, collector_end_us: int
) -> None:
    """The acquiring sender visits forward then reverse for each sequence.

    A previous return ceiling may be one microsecond above the next
    decision floor even for a valid order. This only rejects impossible
    bounds, not uncertainty at that rounding boundary.
    """
    previous: Decision | None = None
    for pair in zip(*ledgers, strict=True):
        for decision in pair:
            if decision.before_us > collector_end_us or (
                decision.after_us is not None and decision.after_us > collector_end_us
            ):
                raise ValueError("collector drained before sender completed")
            if previous is not None and (
                decision.before_us < previous.before_us
                or (previous.after_us is not None and previous.after_us > decision.before_us + 1)
            ):
                raise ValueError("offer ledger contradicts serial sender chronology")
            previous = decision


def _receipt_order(previous: TimeBounds | None, current: TimeBounds) -> None:
    """Successive reads on one collector cannot run out of recorded order."""
    if previous is not None and (current.lo < previous.lo or previous.hi > current.lo + 1):
        raise ValueError("receipt ledger contradicts serial collector chronology")


def _joint_receipt_order(bounds: list[TimeBounds]) -> None:
    """Check that both direction logs can describe one serial collector.

    Sorting uses time, not packet sequence. Equal floors are ordered by
    ceiling; intervals rounded to the same microsecond can be compatible.
    Direction-local ordering has already been checked separately.
    """
    previous: TimeBounds | None = None
    for current in sorted(bounds, key=lambda v: (v.lo, v.hi)):
        _receipt_order(previous, current)
        previous = current


def _largest_retained_gap(bounds: list[TimeBounds]) -> TimeBounds | None:
    """Largest interior separation of all retained read-call envelopes.

    Overlap/touch merges envelopes (rounding may hide order). The gap
    is not a claim that the collector did not poll or that no packets
    arrived. Missing raw rows cannot be reconstructed.
    """
    ordered = sorted(bounds, key=lambda v: (v.lo, v.hi))
    if not ordered:
        return None
    edge = ordered[0].hi
    best: TimeBounds | None = None
    for current in ordered[1:]:
        if current.lo > edge:
            if best is None or current.lo - edge > best.hi - best.lo:
                best = TimeBounds(edge, current.lo)
        edge = max(edge, current.hi)
    return best


def _gap_returns(
    gap: TimeBounds, returned: dict[int, TimeBounds], retained: set[int]
) -> dict[str, int]:
    """Count only complete successful send-call envelopes strictly inside the gap."""
    inside = {seq for seq, stamp in returned.items() if gap.lo < stamp.lo <= stamp.hi < gap.hi}
    return {
        "returned_calls": len(inside),
        "eventually_retained": len(inside & retained),
        "without_exact_receipt": len(inside - retained),
    }


def _offers(
    text: str, plan: OfferSchedule, size: int
) -> tuple[dict[str, int], dict[int, TimeBounds], tuple[AttemptTime, ...], tuple[Decision, ...]]:
    reader = csv.reader(io.StringIO(text), strict=True)
    if next(reader, None) != COLUMNS:
        raise ValueError("expected offer outcome ledger header")
    counts = dict.fromkeys(("returned", "would_block", "skipped_late"), 0)
    successes = {}
    attempts = []
    decisions = []
    for seq in range(plan.roster.start, plan.roster.end):
        row = next(reader, None)
        if row is None or len(row) != len(COLUMNS):
            raise ValueError("incomplete offer roster")
        sequence, due, before, after, outcome, returned = row
        if int(sequence) != seq or int(due) != plan.due(seq) or outcome not in counts:
            raise ValueError("offer does not match ordered plan")
        counts[outcome] += 1
        tick = int(before)
        if outcome == "skipped_late":
            if tick <= plan.due(seq) + plan.tolerance_us or after or returned:
                raise ValueError("invalid skipped decision")
            decisions.append(Decision(tick, None))
            continue
        if not plan.due(seq) <= tick <= plan.due(seq) + plan.tolerance_us:
            raise ValueError("send begins outside declared decision policy")
        stamp = TimeBounds(tick, int(after))
        attempts.append(AttemptTime(seq, stamp))
        decisions.append(Decision(tick, stamp.hi))
        if outcome == "returned":
            if int(returned) != size + FRAME_OVERHEAD:
                raise ValueError("send return length differs from plan")
            successes[seq] = stamp
        elif returned:
            raise ValueError("refused offer has returned octets")
    if next(reader, None) is not None:
        raise ValueError("extra offer outcome row")
    return counts, successes, tuple(attempts), tuple(decisions)


def replay(
    directory: Path,
    count: int,
    size: int,
    period_us: int,
    tolerance_us: int,
    pause_us: int,
    *,
    ipv4_loopback: bool = False,
    rxq_overflow: bool = False,
    include_read_gap: bool = False,
    include_phase_trace: bool = False,
) -> dict[str, object]:
    """Check against an independently supplied relative plan, not log-derived counts."""
    if any(type(v) is not int for v in (count, size, period_us, tolerance_us, pause_us)):
        raise ValueError("integer plan required")
    if not (
        1 <= count <= MAX_COUNT
        and 1 <= size <= MAX_USEFUL_OCTETS
        and 1000 <= period_us
        and 0 <= tolerance_us < period_us
        and 0 <= pause_us <= count * period_us <= MAX_DURATION_US
    ):
        raise ValueError("outside bounded local rehearsal parameters")
    if rxq_overflow and not ipv4_loopback:
        raise ValueError("queue probe requires explicit IPv4 loopback mode")
    capture = IPV4_CAPTURE if ipv4_loopback else CAPTURE
    classification = IPV4_CLASSIFICATION if ipv4_loopback else UNIX_CLASSIFICATION
    report = _object(
        decode_json(_read(directory / REPORT)),
        {
            "classification",
            "capture",
            "epoch",
            "plan",
            "useful_octets",
            "planned_pause_us",
            "collector_read_loop_us",
            "directions",
            "capture_complete",
            "service_qualified",
        },
        "report",
    )
    if (
        report["classification"] != classification
        or report["capture"] != capture
        or report["epoch"] != EPOCH
        or report["capture_complete"] is not False
        or report["service_qualified"] is not False
        or not _same_json(report["useful_octets"], size)
        or not _same_json(report["planned_pause_us"], pause_us)
    ):
        raise ValueError("report scope does not match local rehearsal")
    raw_plan = _object(
        report["plan"],
        {"start_us", "end_us", "period_us", "tolerance_us", "first_sequence"},
        "plan",
    )
    start = raw_plan["start_us"]
    if type(start) is not int:
        raise ValueError("invalid plan start")
    plan = OfferSchedule(start, start + count * period_us, period_us, tolerance_us)
    if not _same_json(raw_plan, asdict(plan)):
        raise ValueError("relative plan differs from report")
    read_interval = report["collector_read_loop_us"]
    if not isinstance(read_interval, list) or len(read_interval) != 2:
        raise ValueError("invalid collector interval")
    read_start, read_end = read_interval
    if (
        type(read_start) is not int
        or type(read_end) is not int
        or not start + pause_us <= read_start <= read_end
    ):
        raise ValueError("collector interval contradicts planned initial pause")
    report_directions = _object(report["directions"], set(DIRECTIONS), "direction roster")
    directions = {}
    decision_ledgers = []
    probe_bounds: list[TimeBounds] = []
    retained_bounds: list[TimeBounds] = []
    gap_data: dict[str, tuple[dict[int, TimeBounds], set[int]]] = {}
    phase_reads: dict[str, list[TimeBounds]] = {d: [] for d in DIRECTIONS}
    for direction, stream in zip(DIRECTIONS, STREAMS, strict=True):
        fields = {
            "stream_id",
            "send_buffer_bytes",
            "outcomes",
            "schedule",
            "writer",
            "raw",
            "offers",
        }
        if ipv4_loopback:
            fields.add("receive_buffer_bytes")
        if rxq_overflow:
            fields.add("rxq_probe")
        candidate = report_directions[direction]
        if isinstance(candidate, dict) and ("rxq_probe" in candidate) != rxq_overflow:
            raise ValueError("queue probe mode does not match independently declared plan")
        entry = _object(candidate, fields, "direction")
        if not _same_json(entry["stream_id"], stream):
            raise ValueError("wrong stream")
        if type(entry["send_buffer_bytes"]) is not int or entry["send_buffer_bytes"] <= 0:
            raise ValueError("missing actual send buffer size")
        if ipv4_loopback and (
            type(entry["receive_buffer_bytes"]) is not int or entry["receive_buffer_bytes"] <= 0
        ):
            raise ValueError("missing actual receive buffer size")
        root = directory / direction
        offers = _verified(root / "offer-outcomes.csv", entry["offers"])
        raw = _verified(root / "raw-receipts.csv", entry["raw"])
        counts, successes, attempts, decisions = _offers(offers, plan, size)
        decision_ledgers.append(decisions)
        schedule = asdict(audit(plan, attempts, collection_complete=True))
        if not _same_json(entry["outcomes"], counts) or not _same_json(entry["schedule"], schedule):
            raise ValueError("offer audit differs from report")
        seen = set()
        previous_arrival: TimeBounds | None = None
        for observed in iter_raw_receipts(
            io.StringIO(raw),
            capture=capture,
            direction=direction,
            epoch=EPOCH,
            stream_id=stream,
            max_rows=count,
            local_duplex_payload_octets=size,
        ):
            _receipt_order(previous_arrival, observed.arrival_us)
            previous_arrival = observed.arrival_us
            seq = observed.receipt.seq
            if (
                seq not in successes
                or seq in seen
                or not observed.receipt.integrity_ok
                or observed.receipt.useful_octets != size
                or observed.arrival_us.lo < read_start
                or observed.arrival_us.hi > read_end
                or observed.arrival_us.hi < successes[seq].lo
            ):
                raise ValueError("receipt incompatible with local returned offer")
            seen.add(seq)
            retained_bounds.append(observed.arrival_us)
            if include_phase_trace:
                phase_reads[direction].append(observed.arrival_us)
        # UDP send success only means accepted by the local socket API. It
        # does not establish receiver delivery, even on loopback. Unix mode
        # retains its original stricter local queue reconciliation contract.
        if not ipv4_loopback and seen != set(successes):
            raise ValueError("returned offer missing exact retained receipt")
        if not _same_json(
            entry["writer"],
            {
                "observed": len(seen),
                "written": len(seen),
                "truncated": 0,
                "unresolved": 0,
                "incompatible_length": 0,
                "over_row_limit": 0,
                "write_failed_records": 0,
                "state": "flushed",
            },
        ):
            raise ValueError("writer report not reconciled")
        telemetry = (
            target_b_rxq.reconcile(
                entry["rxq_probe"],
                direction,
                max(read_end, plan.end_us),
                len(successes) - len(seen),
            )
            if rxq_overflow
            else {}
        )
        if rxq_overflow:
            # The acquisition reads markers serially in DIRECTIONS order.
            # Reconcile validates each probe's scope and scalar types first.
            probe = entry["rxq_probe"]
            probe_bounds.append(TimeBounds(probe["read_lo_us"], probe["read_hi_us"]))
        if include_read_gap:
            gap_data[direction] = (successes, seen)
        directions[direction] = {
            **telemetry,
            "outcomes": counts,
            "schedule": schedule,
            **(
                {"returned_without_exact_receipt": len(successes) - len(seen)}
                if ipv4_loopback
                else {}
            ),
            "exact_retained": len(seen),
            "exact_retained_useful_bits": len(seen) * size * 8,
        }
    _serial_chronology((decision_ledgers[0], decision_ledgers[1]), collector_end_us=read_end)
    _joint_receipt_order(retained_bounds)
    if rxq_overflow:
        forward, reverse = probe_bounds
        # Flooring starts and ceiling ends can produce one microsecond of
        # apparent overlap even for a valid serial call order.
        if reverse.lo < forward.lo or forward.hi > reverse.lo + 1:
            raise ValueError("queue probe chronology contradicts serial direction order")
    result: dict[str, object] = {
        "classification": (
            "reconciled_ipv4_loopback_files_only"
            if ipv4_loopback
            else "reconciled_local_files_only"
        ),
        "planned_pause_us": pause_us,
        "actual_initial_read_loop_delay_us": read_start - start,
        "directions": directions,
        "capture_complete": False,
        "service_qualified": False,
    }

    gap = (
        _largest_retained_gap(retained_bounds) if include_read_gap or include_phase_trace else None
    )
    if include_read_gap:
        result["largest_interior_retained_read_gap"] = (
            None
            if gap is None
            else {
                "between_envelopes_us": [gap.lo, gap.hi],
                "separation_us": gap.hi - gap.lo,
                "directions": {
                    direction: _gap_returns(gap, *gap_data[direction]) for direction in DIRECTIONS
                },
            }
        )
    if include_phase_trace:
        result["collector_phase_diagnostic"] = replay_phase_trace(
            directory,
            phase_reads,
            collector_start_us=read_start,
            collector_end_us=read_end,
            gap=gap,
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for name in ("count", "size", "period-us", "tolerance-us", "pause-us"):
        parser.add_argument(f"--{name}", required=True, type=int)
    parser.add_argument("--ipv4-loopback", action="store_true")
    parser.add_argument("--rxq-overflow", action="store_true")
    parser.add_argument("--read-gap", action="store_true")
    parser.add_argument("--phase-trace", action="store_true")
    args = parser.parse_args()
    try:
        result = replay(
            args.directory,
            args.count,
            args.size,
            args.period_us,
            args.tolerance_us,
            args.pause_us,
            ipv4_loopback=args.ipv4_loopback,
            rxq_overflow=args.rxq_overflow,
            include_read_gap=args.read_gap,
            include_phase_trace=args.phase_trace,
        )
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
