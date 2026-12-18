"""Offline receiver evidence for a fixed, predeclared UDP test sequence."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SequenceSpan:
    """Half-open unwrapped sequence numbers; one accepted stream and window."""

    start: int
    end: int

    def __post_init__(self) -> None:
        if (
            type(self.start) is not int
            or type(self.end) is not int
            or not 0 <= self.start < self.end
        ):
            raise ValueError("sequence range must have ordered nonnegative integer endpoints")

    @property
    def count(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class ReceiverPlan:
    expected: SequenceSpan
    useful_octets_per_packet: int

    def __post_init__(self) -> None:
        size = self.useful_octets_per_packet
        if type(size) is not int or size <= 0:
            raise ValueError("useful payload size must be a positive integer")

    @property
    def useful_bits_per_packet(self) -> int:
        return 8 * self.useful_octets_per_packet


@dataclass(frozen=True)
class Receipt:
    """One receiver record in arrival order, after offline stream filtering."""

    seq: int
    useful_octets: int
    integrity_ok: bool

    def __post_init__(self) -> None:
        if type(self.seq) is not int or self.seq < 0:
            raise ValueError("receipt sequence must be a nonnegative integer")
        if type(self.useful_octets) is not int or self.useful_octets < 0:
            raise ValueError("receipt useful octets must be a nonnegative integer")
        if type(self.integrity_ok) is not bool:
            raise ValueError("receipt integrity must be explicitly boolean")
