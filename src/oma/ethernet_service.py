"""Ideal full-duplex Ethernet MAC service ceilings, not measurements or pacing."""

from dataclasses import dataclass
from fractions import Fraction

GIGABIT = 1_000_000_000
PREAMBLE_SFD_OCTETS = 8
INTERFRAME_OCTET_TIMES = 12


@dataclass(frozen=True)
class UdpFrame:
    """One unfragmented UDP datagram per Ethernet II frame."""

    udp_payload_octets: int
    ipv4_header_octets: int = 20
    vlan_tag: bool = False
    excluded_payload_octets: int = 0

    def __post_init__(self) -> None:
        h = self.ipv4_header_octets
        if type(h) is not int or not 20 <= h <= 60 or h % 4:
            raise ValueError("IPv4 header must be 20 through 60 octets in four-octet steps")
        if type(self.vlan_tag) is not bool:
            raise ValueError("vlan_tag must be boolean")
        maximum = 1500 - h - 8
        if type(self.udp_payload_octets) is not int or not 0 <= self.udp_payload_octets <= maximum:
            raise ValueError("UDP payload must fit an unfragmented IPv4 Ethernet frame")

        excluded = self.excluded_payload_octets
        if type(excluded) is not int or not 0 <= excluded <= self.udp_payload_octets:
            raise ValueError("excluded payload octets must fit the UDP payload")

    @property
    def useful_bits(self) -> int:
        """Test-sequence and application metadata occupy wire time, not useful bits."""
        return 8 * (self.udp_payload_octets - self.excluded_payload_octets)

    @property
    def mac_frame_octets(self) -> int:
        """Destination address through FCS, including minimum-frame padding."""
        tag = 4 if self.vlan_tag else 0
        return max(64, 14 + tag + self.ipv4_header_octets + 8 + self.udp_payload_octets + 4)

    @property
    def slot_octets(self) -> int:
        """MAC occupancy including preamble and steady-stream inter-frame gap."""
        return PREAMBLE_SFD_OCTETS + self.mac_frame_octets + INTERFRAME_OCTET_TIMES


def _positive_integer(value: int, label: str) -> None:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{label} must be a positive integer")


def useful_rate_ceiling(frame: UdpFrame, *, link_bps: int = GIGABIT) -> Fraction:
    """An exact asymptotic ceiling for a continuous same-frame stream in one direction."""
    _positive_integer(link_bps, "MAC link rate")
    return Fraction(link_bps * frame.useful_bits, 8 * frame.slot_octets)


def complete_frame_limit(frame: UdpFrame, *, elapsed_us: int, link_bps: int = GIGABIT) -> int:
    """Bound complete serializations in a selected window without charging a final gap."""
    _positive_integer(link_bps, "MAC link rate")
    _positive_integer(elapsed_us, "elapsed microseconds")
    # The interval must contain each counted preamble and frame to FCS.
    # N whole frames require N full slots minus the unneeded trailing gap.
    capacity_bits = Fraction(elapsed_us * link_bps, 1_000_000)
    return (capacity_bits + 8 * INTERFRAME_OCTET_TIMES) // (8 * frame.slot_octets)


@dataclass(frozen=True)
class OfferedStream:
    """Programmed datagram rate; not the rate of successfully delivered datagrams."""

    frame: UdpFrame
    datagrams_per_second: Fraction | int

    def __post_init__(self) -> None:
        rate = self.datagrams_per_second
        if not (type(rate) is int or isinstance(rate, Fraction)) or rate < 0:
            raise ValueError("datagram rate must be nonnegative and exact")

    @property
    def wire_bps(self) -> Fraction:
        return Fraction(self.datagrams_per_second) * 8 * self.frame.slot_octets

    @property
    def offered_useful_bps(self) -> Fraction:
        return Fraction(self.datagrams_per_second) * self.frame.useful_bits


def stream_for_useful_rate(frame: UdpFrame, useful_bps: int) -> OfferedStream:
    """Invert the chosen useful-bit denominator without silently rounding packet rates."""
    _positive_integer(useful_bps, "offered useful rate")
    if frame.useful_bits == 0:
        raise ValueError("positive useful rate requires useful bits in each datagram")
    return OfferedStream(frame, Fraction(useful_bps, frame.useful_bits))


@dataclass(frozen=True)
class DirectionBudget:
    link_bps: int
    reserved_bps: int
    offered_wire_bps: Fraction
    offered_useful_bps: Fraction

    @property
    def slack_bps(self) -> Fraction:
        return self.link_bps - self.reserved_bps - self.offered_wire_bps

    @property
    def status(self) -> str:
        if self.slack_bps < 0:
            return "exceeds_declared_budget"
        if self.slack_bps == 0:
            return "no_headroom"
        return "within_ideal_budget"


def direction_budget(
    streams: tuple[OfferedStream, ...], *, link_bps: int = GIGABIT, reserved_bps: int = 0
) -> DirectionBudget:
    """Sum streams sharing one transmission direction only."""
    _positive_integer(link_bps, "MAC link rate")
    if type(reserved_bps) is not int or not 0 <= reserved_bps <= link_bps:
        raise ValueError("reserved wire rate must be between zero and the MAC rate")
    return DirectionBudget(
        link_bps,
        reserved_bps,
        sum((s.wire_bps for s in streams), start=Fraction(0)),
        sum((s.offered_useful_bps for s in streams), start=Fraction(0)),
    )


def mixed_burst_minimum_us(
    counts: tuple[tuple[UdpFrame, int], ...], *, link_bps: int = GIGABIT
) -> Fraction:
    """Lower bound on time for a finite burst serialized without idle or other traffic."""
    _positive_integer(link_bps, "MAC link rate")
    slots = 0
    for frame, count in counts:
        if type(count) is not int or count < 0:
            raise ValueError("datagram count must be a nonnegative integer")
        slots += frame.slot_octets * count
    if not slots:
        return Fraction(0)
    return Fraction(8 * (slots - INTERFRAME_OCTET_TIMES) * 1_000_000, link_bps)
