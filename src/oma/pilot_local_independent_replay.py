"""Reopen a bounded local independent-offer run and reconcile retained evidence."""

import argparse
import csv
import io
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from typing import Any

from oma import target_b_rxq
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

# Larger than the maximum local 400 * 1472 byte hex export plus metadata.
FILE_CAP = 2_000_000


def _read(path: Path) -> bytes:
    with path.open("rb") as source:
        data = source.read(FILE_CAP + 1)
    if len(data) > FILE_CAP:
        raise ValueError("local evidence exceeds replay cap")
    return data


def _verified(path: Path, record: object) -> str:
    data = _read(path)
    if record != {
        "name": path.name,
        "size_bytes": len(data),
        "sha256": sha256(data).hexdigest(),
    }:
        raise ValueError(f"file manifest mismatch: {path.name}")
    return data.decode("utf-8")


def _offers(
    text: str, plan: OfferSchedule, size: int
) -> tuple[dict[str, int], dict[int, TimeBounds], tuple[AttemptTime, ...]]:
    reader = csv.reader(io.StringIO(text), strict=True)
    if next(reader, None) != COLUMNS:
        raise ValueError("expected offer outcome ledger header")
    counts = dict.fromkeys(("returned", "would_block", "skipped_late"), 0)
    successes = {}
    attempts = []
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
            continue
        if not plan.due(seq) <= tick <= plan.due(seq) + plan.tolerance_us:
            raise ValueError("send begins outside declared decision policy")
        stamp = TimeBounds(tick, int(after))
        attempts.append(AttemptTime(seq, stamp))
        if outcome == "returned":
            if int(returned) != size + FRAME_OVERHEAD:
                raise ValueError("send return length differs from plan")
            successes[seq] = stamp
        elif returned:
            raise ValueError("refused offer has returned octets")
    if next(reader, None) is not None:
        raise ValueError("extra offer outcome row")
    return counts, successes, tuple(attempts)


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
    report: Any = json.loads(_read(directory / REPORT))
    if (
        report["classification"] != classification
        or report["capture"] != capture
        or report["epoch"] != EPOCH
        or report["capture_complete"] is not False
        or report["service_qualified"] is not False
        or report["useful_octets"] != size
        or report["planned_pause_us"] != pause_us
        or set(report["directions"]) != set(DIRECTIONS)
    ):
        raise ValueError("report scope does not match local rehearsal")
    start = report["plan"]["start_us"]
    plan = OfferSchedule(start, start + count * period_us, period_us, tolerance_us)
    if report["plan"] != asdict(plan):
        raise ValueError("relative plan differs from report")
    read_start, read_end = report["collector_read_loop_us"]
    if not start + pause_us <= read_start <= read_end:
        raise ValueError("collector interval contradicts planned initial pause")
    directions = {}
    for direction, stream in zip(DIRECTIONS, STREAMS, strict=True):
        entry = report["directions"][direction]
        if entry["stream_id"] != stream:
            raise ValueError("wrong stream")
        if ipv4_loopback and (
            type(entry.get("receive_buffer_bytes")) is not int or entry["receive_buffer_bytes"] <= 0
        ):
            raise ValueError("missing actual receive buffer size")
        root = directory / direction
        offers = _verified(root / "offer-outcomes.csv", entry["offers"])
        raw = _verified(root / "raw-receipts.csv", entry["raw"])
        counts, successes, attempts = _offers(offers, plan, size)
        schedule = asdict(audit(plan, attempts, collection_complete=True))
        if counts != entry["outcomes"] or schedule != entry["schedule"]:
            raise ValueError("offer audit differs from report")
        seen = set()
        for observed in iter_raw_receipts(
            io.StringIO(raw),
            capture=capture,
            direction=direction,
            epoch=EPOCH,
            stream_id=stream,
            max_rows=count,
            local_duplex_payload_octets=size,
        ):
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
        # UDP send success only means accepted by the local socket API. It
        # does not establish receiver delivery, even on loopback. Unix mode
        # retains its original stricter local queue reconciliation contract.
        if not ipv4_loopback and seen != set(successes):
            raise ValueError("returned offer missing exact retained receipt")
        if entry["writer"] != {
            "observed": len(seen),
            "written": len(seen),
            "truncated": 0,
            "unresolved": 0,
            "incompatible_length": 0,
            "over_row_limit": 0,
            "write_failed_records": 0,
            "state": "flushed",
        }:
            raise ValueError("writer report not reconciled")
        if ("rxq_probe" in entry) != rxq_overflow:
            raise ValueError("queue probe mode does not match independently declared plan")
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
    return {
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for name in ("count", "size", "period-us", "tolerance-us", "pause-us"):
        parser.add_argument(f"--{name}", required=True, type=int)
    parser.add_argument("--ipv4-loopback", action="store_true")
    parser.add_argument("--rxq-overflow", action="store_true")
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
        )
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
