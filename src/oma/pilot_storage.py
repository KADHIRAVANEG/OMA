"""Capacity arithmetic for staged pilot captures, not a loss or I/O audit."""

from dataclasses import dataclass
from typing import Literal


def _nonnegative(name: str, value: int) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


@dataclass(frozen=True)
class CaptureFile:
    """A retained file on a capacity pool, including contemporaneous scratch copies."""

    file_id: str
    pool_id: str
    fixed_bytes: int
    bytes_per_record_max: int
    records_max: int | None

    def __post_init__(self) -> None:
        if not all(isinstance(v, str) and v.strip() for v in (self.file_id, self.pool_id)):
            raise ValueError("file and pool IDs must be nonblank")
        _nonnegative("fixed bytes", self.fixed_bytes)
        _nonnegative("maximum bytes per record", self.bytes_per_record_max)
        if self.bytes_per_record_max == 0:
            raise ValueError("maximum bytes per record must be positive")
        if self.records_max is not None:
            _nonnegative("maximum record count", self.records_max)

    @property
    def upper_bytes(self) -> int | None:
        if self.records_max is None:
            return None
        return self.fixed_bytes + self.records_max * self.bytes_per_record_max


@dataclass(frozen=True)
class CapacityPool:
    """Single shared usable budget for all paths on one allocation boundary."""

    pool_id: str
    writable_bytes: int
    reserve_bytes: int

    def __post_init__(self) -> None:
        if not isinstance(self.pool_id, str) or not self.pool_id.strip():
            raise ValueError("pool ID must be nonblank")
        _nonnegative("writable bytes", self.writable_bytes)
        _nonnegative("reserve bytes", self.reserve_bytes)
        if self.reserve_bytes > self.writable_bytes:
            raise ValueError("reserve exceeds writable bytes")


@dataclass(frozen=True)
class PoolScreen:
    pool_id: str
    usable_bytes: int
    bounded_file_bytes: int
    unknown_files: tuple[str, ...]
    status: Literal["fits_declared_bounds", "known_budget_exceeded", "indeterminate"]


def screen_capture_storage(
    pools: tuple[CapacityPool, ...], files: tuple[CaptureFile, ...]
) -> tuple[PoolScreen, ...]:
    """Compare simultaneously retained file envelopes against shared writable bytes.

    Offered packet counts do not bound receiver records. A capture stop cap can
    bound bytes, but passing this screen does not establish lossless logging.
    """
    by_pool = {pool.pool_id: pool for pool in pools}
    if not pools or len(by_pool) != len(pools):
        raise ValueError("supply nonempty, distinct capacity pools")
    if not files or len({f.file_id for f in files}) != len(files):
        raise ValueError("supply nonempty, distinct capture files")
    if any(f.pool_id not in by_pool for f in files):
        raise ValueError("every file must have a declared capacity pool")

    result: list[PoolScreen] = []
    for pool in pools:
        local = [f for f in files if f.pool_id == pool.pool_id]
        if not local:
            raise ValueError("every declared pool must account for at least one file")
        known = sum(bound for f in local if (bound := f.upper_bytes) is not None)
        unknown = tuple(f.file_id for f in local if f.upper_bytes is None)
        usable = pool.writable_bytes - pool.reserve_bytes
        status: Literal["fits_declared_bounds", "known_budget_exceeded", "indeterminate"]
        if known > usable:
            status = "known_budget_exceeded"
        elif unknown:
            status = "indeterminate"
        else:
            status = "fits_declared_bounds"
        result.append(PoolScreen(pool.pool_id, usable, known, unknown, status))
    return tuple(result)
