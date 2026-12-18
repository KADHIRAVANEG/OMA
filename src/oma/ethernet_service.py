"""Ideal full-duplex Ethernet MAC service ceilings, not measurements or pacing."""

from dataclasses import dataclass

GIGABIT = 1_000_000_000
PREAMBLE_SFD_OCTETS = 8
INTERFRAME_OCTET_TIMES = 12


@dataclass(frozen=True)
class UdpFrame:
    """One unfragmented UDP datagram per Ethernet II frame."""

    udp_payload_octets: int

    def __post_init__(self) -> None:
        if type(self.udp_payload_octets) is not int or not 0 <= self.udp_payload_octets <= 1472:
            raise ValueError("UDP payload must fit an unfragmented IPv4 Ethernet frame")

    @property
    def mac_frame_octets(self) -> int:
        """Destination address through FCS, including minimum-frame padding."""
        return max(64, 14 + 20 + 8 + self.udp_payload_octets + 4)

    @property
    def slot_octets(self) -> int:
        """MAC occupancy including preamble and steady-stream inter-frame gap."""
        return PREAMBLE_SFD_OCTETS + self.mac_frame_octets + INTERFRAME_OCTET_TIMES
