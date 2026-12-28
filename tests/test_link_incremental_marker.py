"""Independent partition controls for incremental candidate observation."""

from itertools import product

import pytest

from oma.link_incremental_marker import IncrementalMarkerScanner, MarkerEvent, MarkerTail


def split_oracle(wire, marker, cap):
    segments = wire.split(bytes([marker]))
    if len(segments) == 1:
        return [], MarkerTail("unsynchronized", 0)
    result = []
    for value in segments[1:-1]:
        if len(value) > cap:
            result.append(MarkerEvent("oversized"))
        elif value:
            result.append(MarkerEvent("candidate", value))
        else:
            result.append(MarkerEvent("empty"))
    last = segments[-1]
    tail = (
        MarkerTail("discarding", 0)
        if len(last) > cap
        else MarkerTail("pending", len(last))
        if last
        else MarkerTail("between_markers", 0)
    )
    return result, tail


def all_chunkings(wire):
    if not wire:
        yield ()
        return
    for bits in product((False, True), repeat=len(wire) - 1):
        cuts = [0] + [i + 1 for i, cut in enumerate(bits) if cut] + [len(wire)]
        yield tuple(wire[a:b] for a, b in zip(cuts[:-1], cuts[1:], strict=True))


def collect(chunks, marker, cap):
    scanner = IncrementalMarkerScanner(marker=marker, encoded_cap=cap)
    events = []
    for chunk in chunks:
        # No data is a no-op; the next actual byte continues the same state.
        before = scanner.tail
        for octet in chunk:
            event = scanner.push_octet(octet)
            if event is not None:
                events.append(event)
            assert scanner.tail.pending_octets <= cap
        if not chunk:
            assert scanner.tail == before
    tail = scanner.end_observation()
    assert scanner.tail == MarkerTail("unsynchronized", 0)
    return events, tail


@pytest.mark.parametrize("marker", [0, 0x7E])
def test_every_partition_of_short_corpus_matches_independent_oracle(marker):
    for n in range(7):
        for values in product((marker, 0x41, 0x42), repeat=n):
            wire = bytes(values)
            for cap in (1, 2, 4):
                expected = split_oracle(wire, marker, cap)
                for chunks in all_chunkings(wire):
                    assert collect(chunks, marker, cap) == expected


def test_every_single_cut_and_empty_chunk_inside_actual_short_framed_burst():
    flag = b"\0"
    records = tuple(b"\x4b" + bytes([v]) * 74 for v in (65, 66, 67))
    wire = flag + flag.join(records) + flag
    assert len(wire) == 229
    expected = (
        [MarkerEvent("candidate", body) for body in records],
        MarkerTail("between_markers", 0),
    )
    for cut in range(len(wire) + 1):
        assert collect((wire[:cut], b"", wire[cut:]), 0, 75) == expected


def test_discard_until_marker_without_retained_length_or_false_recovery():
    scanner = IncrementalMarkerScanner(marker=0, encoded_cap=4)
    for octet in b"prefix\x00abcd":
        assert scanner.push_octet(octet) is None
    assert scanner.tail == MarkerTail("pending", 4)
    for _ in range(100_000):
        assert scanner.push_octet(0x41) is None
        assert scanner.tail == MarkerTail("discarding", 0)
    assert scanner.push_octet(0) == MarkerEvent("oversized")
    assert scanner.push_octet(0x42) is None
    assert scanner.push_octet(0) == MarkerEvent("candidate", b"B")
    assert scanner.push_octet(0) == MarkerEvent("empty")


def test_incomplete_observation_does_not_emit_or_join_next_observation():
    scanner = IncrementalMarkerScanner(marker=0, encoded_cap=4)
    for octet in b"\0ABC":
        assert scanner.push_octet(octet) is None
    assert scanner.end_observation() == MarkerTail("pending", 3)
    for octet in b"D\0":
        assert scanner.push_octet(octet) is None
    assert scanner.end_observation() == MarkerTail("between_markers", 0)
    for octet in b"\0ABCDE":
        assert scanner.push_octet(octet) is None
    assert scanner.end_observation() == MarkerTail("discarding", 0)


@pytest.mark.parametrize("invalid", [-1, 256, True, 1.0])
def test_invalid_octet_never_mutates_pending_candidate(invalid):
    scanner = IncrementalMarkerScanner(marker=0, encoded_cap=4)
    scanner.push_octet(0)
    scanner.push_octet(0x41)
    with pytest.raises(ValueError, match="octet"):
        scanner.push_octet(invalid)
    assert scanner.tail == MarkerTail("pending", 1)
    assert scanner.push_octet(0) == MarkerEvent("candidate", b"A")


@pytest.mark.parametrize(("marker", "cap"), [(True, 1), (256, 1), (0, True), (0, 0)])
def test_invalid_profile(marker, cap):
    with pytest.raises(ValueError):
        IncrementalMarkerScanner(marker=marker, encoded_cap=cap)
