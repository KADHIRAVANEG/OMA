"""Qualify retained read-to-clear status observations, without contacting a meter."""

from dataclasses import dataclass

from oma.meter_coverage import MeterInterval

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


@dataclass(frozen=True)
class Witness:
    model: str
    element: str
    epoch: str
    owner: str
    mask: int
    activation_filter_verified: bool | None
    initially_inactive_verified: bool | None
    exclusive_reset_free_epoch_verified: bool | None

    def __post_init__(self) -> None:
        if any(
            not isinstance(x, str) or not x.strip()
            for x in (self.model, self.element, self.epoch, self.owner)
        ):
            raise ValueError("model, element, epoch and owner are required")
        mask_seen(0, self.mask)
        if self.mask & (self.mask - 1):
            raise ValueError("declare one target bit per witness")
        flags = (
            self.activation_filter_verified,
            self.initially_inactive_verified,
            self.exclusive_reset_free_epoch_verified,
        )
        if any(type(x) is not bool and x is not None for x in flags):
            raise ValueError("witness flags must be boolean or unknown")

    def exclusions(self) -> tuple[str, ...]:
        reasons = []
        if self.activation_filter_verified is not True:
            reasons.append("target_event_filter_unverified")
        if self.initially_inactive_verified is not True:
            reasons.append("initial_condition_not_verified_inactive")
        if self.exclusive_reset_free_epoch_verified is not True:
            reasons.append("undocumented_clear_reset_or_reader_possible")
        return tuple(reasons)


def bracket_exclusions(window: MeterInterval, rows: tuple[IssuedRead, ...]) -> tuple[str, ...]:
    if not rows or rows[0].closed_us > window.start_us or rows[-1].issue_us < window.end_us:
        return ("missing_definite_start_clear_or_end_read",)
    if rows[0].raw is None:
        return ("initial_clear_reply_missing",)
    return ()


@dataclass(frozen=True)
class Result:
    status: str
    reasons: tuple[str, ...]
    flagged_reads: tuple[str, ...] = ()
    definite_in_window: tuple[str, ...] = ()


def assess(window: MeterInterval, rows: tuple[IssuedRead, ...], witness: Witness) -> Result:
    reasons = (
        witness.exclusions()
        + ledger_exclusions(rows, witness.owner)
        + bracket_exclusions(window, rows)
    )
    missing = tuple(r.key for r in rows if r.raw is None)
    if missing:
        reasons += tuple(f"{key}:issued_read_reply_missing" for key in missing)
    flagged = tuple(r.key for r in rows[1:] if r.raw is not None and mask_seen(r.raw, witness.mask))
    if flagged:
        trustworthy_scope = (
            witness.activation_filter_verified is True
            and witness.exclusive_reset_free_epoch_verified is True
            and not ledger_exclusions(rows, witness.owner)
        )
        definite = tuple(
            row.key
            for previous, row in zip(rows, rows[1:], strict=False)
            if trustworthy_scope
            and row.key in flagged
            and previous.raw is not None
            and previous.issue_us >= window.start_us
            and row.closed_us < window.end_us
        )
        return Result("flag_retained", reasons, flagged, definite)
    return Result("unknown" if reasons else "no_event_in_qualified_history", reasons)


def target_event_excluded(result: Result) -> bool | None:
    """Normalize this status-only input; it covers only the declared flag."""
    if result.definite_in_window:
        return False
    if result.status == "no_event_in_qualified_history":
        return True
    return None
