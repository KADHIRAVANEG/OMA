"""Offline counterexample, not a traffic generator or an iperf3 implementation."""

from typing import NamedTuple

import pytest


class Counters(NamedTuple):
    datagram_bytes_received: int
    highest_sequence: int
    estimated_missing: int
    nonadvancing_arrivals: int


def project_arrivals(arrivals: tuple[int, ...], length: int) -> Counters:
    """Narrow projection of ESnet iperf3 3.22.2, iperf_udp.c:112–207.

    One stream, starting from zero, with full fixed-size records and no omitted
    interval, offload, wrap or receiver-window ambiguity. Intentionally excludes
    jitter and reporting times.
    """
    highest = estimated_missing = nonadvancing = 0
    for seq in arrivals:
        if seq > highest:
            estimated_missing += seq - highest - 1
            highest = seq
        else:
            nonadvancing += 1
            estimated_missing = max(estimated_missing - 1, 0)
    return Counters(len(arrivals) * length, highest, estimated_missing, nonadvancing)


def test_same_udp_counters_have_different_unique_useful_payload() -> None:
    offered = {1, 2, 3, 4}
    reordered = (1, 3, 2)
    duplicate = (1, 3, 1)
    udp_octets, header_octets = 1200, 16
    assert project_arrivals(reordered, udp_octets) == project_arrivals(duplicate, udp_octets)
    assert project_arrivals(duplicate, udp_octets) == Counters(3600, 3, 0, 1)
    assert [len(set(seq)) * (udp_octets - header_octets) * 8 for seq in (reordered, duplicate)] == [
        28_416,
        18_944,
    ]
    assert offered - set(reordered) == {4}
    assert offered - set(duplicate) == {2, 4}


@pytest.mark.parametrize(
    ("arrivals", "count"),
    [((1, 2, 3), Counters(3600, 3, 0, 0)), ((1, 3), Counters(2400, 3, 1, 0))],
)
def test_trailing_sender_id_not_detectable_from_receiver_highwater(
    arrivals: tuple[int, ...], count: Counters
) -> None:
    assert project_arrivals(arrivals, 1200) == count
    assert 4 not in arrivals
