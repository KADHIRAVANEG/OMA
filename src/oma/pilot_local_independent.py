"""Bounded duplex local offer/collector rehearsal with intentionally paused reads."""

import argparse
import csv
import json
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path
from threading import Event
from time import monotonic_ns, sleep

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import MAX_USEFUL_OCTETS, PilotFrame, local_duplex_payload
from oma.pilot_local_stream import DIRECTIONS, EPOCH, STREAMS, _file_record
from oma.pilot_offer_schedule import AttemptTime, OfferSchedule, audit
from oma.pilot_receipt_local import read_local_observation
from oma.pilot_receipt_writer import RawReceiptWriter

CAPTURE = "local-independent"
REPORT = "independent-acquisition.json"
MAX_COUNT = 400
MAX_DURATION_US = 2_000_000
COLUMNS = ["sequence", "due_us", "before_us", "after_us", "outcome", "returned_octets"]


def _wait_until(tick_us: int) -> None:
    while (remaining := tick_us * 1000 - monotonic_ns()) > 0:
        sleep(remaining / 1e9)


def run(
    directory: Path, count: int, size: int, period_us: int, tolerance_us: int, pause_us: int
) -> dict[str, object]:
    if sys.platform != "linux":
        raise ValueError("requires Linux anonymous Unix datagram sockets")
    if any(type(v) is not int for v in (count, size, period_us, tolerance_us, pause_us)):
        raise ValueError("integer parameters required")
    if not (
        1 <= count <= MAX_COUNT
        and 1 <= size <= MAX_USEFUL_OCTETS
        and 1000 <= period_us
        and 0 <= tolerance_us < period_us
        and 0 <= pause_us <= count * period_us <= MAX_DURATION_US
    ):
        raise ValueError("outside bounded local rehearsal parameters")
    # Generate payloads before scheduling so payload preparation is not the pacing experiment.
    frames = [
        [
            PilotFrame(stream, seq, local_duplex_payload(stream, seq, size)).encode()
            for seq in range(count)
        ]
        for stream in STREAMS
    ]
    directory.mkdir()
    roots = [directory / direction for direction in DIRECTIONS]
    for root in roots:
        root.mkdir()
    events: list[list[tuple[int, int, int | None, int | None, str, int | None]]] = [[], []]
    attempts: list[list[AttemptTime]] = [[], []]
    done = Event()
    with ExitStack() as stack:
        writers = [
            RawReceiptWriter(
                stack.enter_context(
                    (root / "raw-receipts.csv").open("x", newline="", encoding="utf-8")
                ),
                capture=CAPTURE,
                direction=direction,
                epoch=EPOCH,
                max_rows=count,
            )
            for direction, root in zip(DIRECTIONS, roots, strict=True)
        ]
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
        stack.enter_context(left)
        stack.enter_context(right)
        left.setblocking(False)
        right.setblocking(False)
        # Limit the requested send buffer, but do not assume a particular actual queue capacity.
        for sock in (left, right):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 8192)
        send_buffers = [
            sock.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF) for sock in (left, right)
        ]
        start = monotonic_ns() // 1000 + 100_000
        plan = OfferSchedule(start, start + count * period_us, period_us, tolerance_us)

        def collect() -> tuple[int, int]:
            _wait_until(start + pause_us)
            read_start = monotonic_ns() // 1000
            hard_stop = plan.end_us + 3_000_000
            while monotonic_ns() // 1000 < hard_stop:
                finished = done.is_set()
                any_read = False
                for i, sock in enumerate((right, left)):
                    try:
                        record = read_local_observation(sock)
                    except BlockingIOError:
                        continue
                    writers[i].record(record.time, record.data, boundary=record.boundary)
                    any_read = True
                # Only declare drained after a full empty pass begun after the sender stopped.
                if finished and not any_read:
                    return read_start, (monotonic_ns() + 999) // 1000
                if not any_read:
                    sleep(0.0001)
            raise TimeoutError("local collector did not drain within bounded time")

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(collect)
            try:
                for seq in range(count):
                    due = plan.due(seq)
                    _wait_until(due)
                    for i, sock in enumerate((left, right)):
                        raw = frames[i][seq]
                        before = monotonic_ns() // 1000
                        if before > due + tolerance_us:
                            events[i].append((seq, due, before, None, "skipped_late", None))
                            continue
                        try:
                            returned = sock.send(raw)
                            outcome = "returned"
                        except BlockingIOError:
                            returned = None
                            outcome = "would_block"
                        after = (monotonic_ns() + 999) // 1000
                        attempts[i].append(AttemptTime(seq, TimeBounds(before, after)))
                        events[i].append((seq, due, before, after, outcome, returned))
                        if returned is not None and returned != len(raw):
                            raise OSError("partial local datagram send")
            finally:
                done.set()
            read_start, read_end = future.result()
        reports = [writer.flush_and_seal() for writer in writers]
    directions = {}
    for i, (root, direction, report) in enumerate(zip(roots, DIRECTIONS, reports, strict=True)):
        path = root / "offer-outcomes.csv"
        with path.open("x", newline="", encoding="utf-8") as file:
            ledger = csv.writer(file, lineterminator="\n")
            ledger.writerow(COLUMNS)
            ledger.writerows(events[i])
        counts = {
            name: sum(row[4] == name for row in events[i])
            for name in ("returned", "would_block", "skipped_late")
        }
        directions[direction] = {
            "stream_id": STREAMS[i],
            "send_buffer_bytes": send_buffers[i],
            "outcomes": counts,
            "schedule": asdict(audit(plan, tuple(attempts[i]), collection_complete=True)),
            "writer": asdict(report),
            "raw": _file_record(root / "raw-receipts.csv"),
            "offers": _file_record(path),
        }
    result = {
        "classification": "linux_local_independent_offer_only",
        "capture": CAPTURE,
        "epoch": EPOCH,
        "plan": asdict(plan),
        "useful_octets": size,
        "planned_pause_us": pause_us,
        "collector_read_loop_us": [read_start, read_end],
        "directions": directions,
        "capture_complete": False,
        "service_qualified": False,
    }
    staging = directory / (REPORT + ".pending")
    staging.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    staging.rename(directory / REPORT)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    for name in ("count", "size", "period-us", "tolerance-us", "pause-us"):
        parser.add_argument(f"--{name}", required=True, type=int)
    args = parser.parse_args()
    try:
        result = run(
            args.new_directory,
            args.count,
            args.size,
            args.period_us,
            args.tolerance_us,
            args.pause_us,
        )
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
