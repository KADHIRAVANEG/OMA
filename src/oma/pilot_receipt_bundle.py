"""Create and replay small file-backed raw receipt shakedown bundles."""

import hashlib
import io
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame_io import normalize
from oma.pilot_receipt_writer import Boundary, RawReceiptWriter, RecorderReport

RAW_NAME = "raw-receipts.csv"
REPORT_NAME = "writer-report.json"
RAW_BUNDLE_MAX_BYTES = 16 * 1024 * 1024
_MAX_REPORT_BYTES = 16 * 1024


@dataclass(frozen=True)
class ReceiptScope:
    capture: str
    direction: str
    epoch: str
    stream_id: int
    max_rows: int

    def __post_init__(self) -> None:
        values = (self.capture, self.direction, self.epoch)
        if any(
            not isinstance(s, str)
            or not 1 <= len(s) <= 128
            or s != s.strip()
            or not s.isprintable()
            for s in values
        ) or self.direction not in ("forward", "reverse"):
            raise ValueError("capture, ordered direction and clock epoch must be explicit")
        if type(self.stream_id) is not int or not 0 <= self.stream_id < 2**64:
            raise ValueError("stream ID must be an unsigned 64-bit integer")
        if type(self.max_rows) is not int or not 1 <= self.max_rows <= 100_000:
            raise ValueError("max rows must be between 1 and 100000")


@dataclass(frozen=True)
class RawObservation:
    time: TimeBounds
    data: bytes
    boundary: Boundary


def _read_bounded(path: Path, size_limit: int) -> bytes:
    with path.open("rb") as source:
        data = source.read(size_limit + 1)
    if len(data) > size_limit:
        raise ValueError(f"{path.name} exceeds the shakedown file limit")
    return data


def write_bundle(
    directory: Path, scope: ReceiptScope, observations: Iterable[RawObservation]
) -> RecorderReport:
    """Preserve partial artifacts without a success report when writing fails."""
    directory.mkdir()
    with (directory / RAW_NAME).open("x", encoding="utf-8", newline="") as destination:
        writer = RawReceiptWriter(
            destination,
            capture=scope.capture,
            direction=scope.direction,
            epoch=scope.epoch,
            max_rows=scope.max_rows,
        )
        for obs in observations:
            writer.record(obs.time, obs.data, boundary=obs.boundary)
        report = writer.flush_and_seal()
    # Only after the file closes. This does not sync storage or attest provenance.
    data = _read_bounded(directory / RAW_NAME, RAW_BUNDLE_MAX_BYTES)
    manifest = {
        "schema": "oma-raw-receipt-bundle-v1",
        "scope": asdict(scope),
        "raw_size": len(data),
        "raw_sha256": hashlib.sha256(data).hexdigest(),
        "writer": asdict(report),
    }
    staging = directory / (REPORT_NAME + ".pending")
    with staging.open("x", encoding="utf-8", newline="\n") as destination:
        json.dump(manifest, destination, indent=2, sort_keys=True)
        destination.write("\n")
    staging.rename(directory / REPORT_NAME)
    return report


@dataclass(frozen=True)
class ReceiptReplay:
    csv: str
    scope: ReceiptScope
    writer: RecorderReport


def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for key, value in pairs:
        if key in row:
            raise ValueError(f"duplicate report field: {key}")
        row[key] = value
    return row


def replay_bundle(
    directory: Path, *, local_duplex_payload_octets: int | None = None
) -> ReceiptReplay:
    """Verify file/report agreement, not the truth of the capture's claims."""
    manifest = json.loads(
        _read_bounded(directory / REPORT_NAME, _MAX_REPORT_BYTES), object_pairs_hook=_json_object
    )
    fields = {"schema", "scope", "raw_size", "raw_sha256", "writer"}
    if (
        not isinstance(manifest, dict)
        or set(manifest) != fields
        or manifest["schema"] != "oma-raw-receipt-bundle-v1"
    ):
        raise ValueError("invalid raw receipt bundle report")
    try:
        scope = ReceiptScope(**manifest["scope"])
        report = RecorderReport(**manifest["writer"])
    except TypeError as exc:
        raise ValueError("invalid scope or writer report fields") from exc
    counted = (
        report.written,
        report.truncated,
        report.unresolved,
        report.incompatible_length,
        report.over_row_limit,
        report.write_failed_records,
    )
    if (
        report.state != "flushed"
        or any(type(x) is not int or x < 0 for x in (*counted, report.observed))
        or sum(counted) != report.observed
        or report.written > scope.max_rows
        or report.write_failed_records != 0
        or (report.over_row_limit > 0 and report.written != scope.max_rows)
    ):
        raise ValueError("writer report is faulted or does not reconcile")
    raw = _read_bounded(directory / RAW_NAME, RAW_BUNDLE_MAX_BYTES)
    if (
        type(manifest["raw_size"]) is not int
        or len(raw) != manifest["raw_size"]
        or hashlib.sha256(raw).hexdigest() != manifest["raw_sha256"]
    ):
        raise ValueError("raw bytes do not match writer report")
    normalized = normalize(
        io.StringIO(raw.decode("utf-8"), newline=""),
        capture=scope.capture,
        direction=scope.direction,
        epoch=scope.epoch,
        stream_id=scope.stream_id,
        max_rows=scope.max_rows,
        local_duplex_payload_octets=local_duplex_payload_octets,
    )
    if len(normalized.splitlines()) - 1 != report.written:
        raise ValueError("raw row count does not match writer report")
    return ReceiptReplay(normalized, scope, report)
