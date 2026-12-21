"""Optional synthetic intake for logical UDP receive records, not live sockets."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Profile:
    """A declared receive stream and its observed socket mode."""

    capture: str
    socket: str
    flow: str
    direction: Literal["ab", "ba"]
    gro: Literal["off", "on", "unknown"]
    header_bytes: int

    def __post_init__(self) -> None:
        if any(not x.strip() for x in (self.capture, self.socket, self.flow)):
            raise ValueError("capture, socket and flow must be identified")
        if self.direction not in ("ab", "ba") or self.gro not in ("off", "on", "unknown"):
            raise ValueError("unexpected direction or socket mode")
        if type(self.header_bytes) is not int or not 0 <= self.header_bytes < 65507:
            raise ValueError("invalid test-application header size")


@dataclass(frozen=True)
class Receive:
    """One logical recvmsg record, not a syscall or one physical packet."""

    witness: str
    profile: Profile
    copied_bytes: int
    reported_bytes: int
    payload_truncated: bool | None
    control_truncated: bool | None
    stride_bytes: int | None

    def __post_init__(self) -> None:
        if not self.witness.strip():
            raise ValueError("receive record identity is required")
        if any(type(x) is not int or x < 0 for x in (self.copied_bytes, self.reported_bytes)):
            raise ValueError("byte lengths must be nonnegative integers")
        if any(
            x is not None and type(x) is not bool
            for x in (self.payload_truncated, self.control_truncated)
        ):
            raise ValueError("truncation witnesses must be boolean or unknown")
        if self.stride_bytes is not None and (
            type(self.stride_bytes) is not int or not 1 <= self.stride_bytes <= 65507
        ):
            raise ValueError("invalid received UDP segment stride")


def incomplete(record: Receive) -> str | None:
    """Why this observation cannot witness complete datagram identities."""
    if record.payload_truncated is True or record.copied_bytes != record.reported_bytes:
        return "incomplete_payload"
    if record.control_truncated is True:
        return "incomplete_control"
    if record.payload_truncated is None or record.control_truncated is None:
        return "missing_truncation_evidence"
    if record.profile.gro == "unknown":
        return "unknown_socket_mode"
    if record.profile.gro == "off" and record.stride_bytes is not None:
        return "inconsistent_socket_mode"
    return None


@dataclass(frozen=True)
class Pieces:
    lengths: tuple[int, ...] | None
    issue: str | None


def split(record: Receive) -> Pieces:
    """Split an attested logical message while retaining the actual shorter tail."""
    cause = incomplete(record)
    if cause:
        return Pieces(None, cause)
    n = record.copied_bytes
    stride = record.stride_bytes
    sizes: tuple[int, ...]
    if stride is None:
        sizes = (n,)
    else:
        if not 1 <= n or n > 64 * stride or n <= stride:
            return Pieces(None, "unsupported_aggregate_shape")
        full, tail = divmod(n, stride)
        sizes = (stride,) * full + ((tail,) if tail else ())
    if any(not record.profile.header_bytes < x <= 65507 for x in sizes):
        return Pieces(None, "outside_test_payload_profile")
    return Pieces(sizes, None)


@dataclass(frozen=True)
class Plan:
    """Frozen offered packet identities and expected UDP payload lengths for one stream."""

    profile: Profile
    sent: tuple[tuple[int, int], ...]

    def __post_init__(self) -> None:
        if len({seq for seq, _ in self.sent}) != len(self.sent):
            raise ValueError("planned sequence IDs must be unique")
        if any(
            type(seq) is not int
            or seq < 0
            or type(n) is not int
            or not self.profile.header_bytes < n <= 65507
            for seq, n in self.sent
        ):
            raise ValueError("malformed planned datagram")


@dataclass(frozen=True)
class Message:
    record: Receive
    decoded_sequences: tuple[int, ...] | None

    def require_profile(self, plan: Plan) -> None:
        if self.record.profile != plan.profile:
            raise ValueError("record cannot be used for another capture, socket, flow or profile")

    def __post_init__(self) -> None:
        if self.decoded_sequences is not None and any(
            type(x) is not int or x < 0 for x in self.decoded_sequences
        ):
            raise ValueError("invalid decoded packet sequence")


@dataclass(frozen=True)
class Checked:
    useful: tuple[tuple[int, int], ...] | None
    issue: str | None


def check(plan: Plan, message: Message) -> Checked:
    """Admit every decoded segment against the offered roster or withhold the record."""
    message.require_profile(plan)
    parts = split(message.record)
    if parts.lengths is None:
        return Checked(None, parts.issue)
    seqs = message.decoded_sequences
    if seqs is None or len(seqs) != len(parts.lengths):
        return Checked(None, "unbound_datagram_identities")
    n_by_id = dict(plan.sent)
    if any(n_by_id.get(i) != n for i, n in zip(seqs, parts.lengths, strict=True)):
        return Checked(None, "planned_payload_mismatch")
    return Checked(
        tuple(
            (seq, n - plan.profile.header_bytes) for seq, n in zip(seqs, parts.lengths, strict=True)
        ),
        None,
    )


@dataclass(frozen=True)
class Receipt:
    accepted_observations: int
    verified_datagrams: int
    verified_unique_datagrams: int
    verified_useful_bytes: int
    duplicate_datagrams: int
    unresolved: tuple[tuple[str, str], ...]
    coverage: Literal["complete_declared", "unresolved"]


def receipt(plan: Plan, messages: tuple[Message, ...], *, collection_complete: bool) -> Receipt:
    """Summarize admitted records; partial counts are not a complete delivery total."""
    if type(collection_complete) is not bool:
        raise ValueError("explicit capture coverage is required")
    ids = [m.record.witness for m in messages]
    if len(set(ids)) != len(ids):
        raise ValueError("receive record identity must be unique")
    seen: dict[int, int] = {}
    unresolved = []
    accepted = datagrams = 0
    for m in messages:
        result = check(plan, m)
        if result.useful is None:
            assert result.issue is not None
            unresolved.append((m.record.witness, result.issue))
            continue
        accepted += 1
        datagrams += len(result.useful)
        seen.update(result.useful)
    return Receipt(
        accepted,
        datagrams,
        len(seen),
        sum(seen.values()),
        datagrams - len(seen),
        tuple(unresolved),
        "complete_declared" if collection_complete and not unresolved else "unresolved",
    )
