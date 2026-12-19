"""Qualify retained read-to-clear status observations, without contacting a meter."""

from dataclasses import dataclass

WT310E_ELEMENT1_CURRENT_PEAK_OVER = 1 << 8


def mask_seen(raw: int, mask: int) -> bool:
    if type(raw) is not int or type(mask) is not int or raw < 0 or mask <= 0:
        raise ValueError("status requires a nonnegative raw integer and a positive mask")
    return bool(raw & mask)


@dataclass(frozen=True)
class IssuedRead:
    key: str
    owner: str
    issue_us: int
    closed_us: int
    raw: int | None

    def __post_init__(self) -> None:
        if any(not isinstance(x, str) or not x.strip() for x in (self.key, self.owner)):
            raise ValueError("issued read key and owner must be declared")
        if (
            type(self.issue_us) is not int
            or type(self.closed_us) is not int
            or self.closed_us < self.issue_us
        ):
            raise ValueError("ordered integer issue and close times required")
        if self.raw is not None and (type(self.raw) is not int or self.raw < 0):
            raise ValueError("reply must be a retained integer or absent")


def ledger_exclusions(rows: tuple[IssuedRead, ...], owner: str) -> tuple[str, ...]:
    reasons = []
    if len({r.key for r in rows}) != len(rows):
        reasons.append("duplicate_issued_read")
    if any(r.owner != owner for r in rows):
        reasons.append("reader_identity_conflict")
    if any(
        a.closed_us > b.issue_us or a.issue_us >= b.issue_us
        for a, b in zip(rows, rows[1:], strict=False)
    ):
        reasons.append("reads_not_strictly_ordered_and_serialized")
    return tuple(reasons)
