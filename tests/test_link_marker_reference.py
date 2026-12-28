"""Controls on actual finite encoded byte strings, independent content oracle."""

from itertools import product

import pytest

from oma.link_framing_reference import delimited_burst_octets
from oma.link_marker_reference import MarkerScan, scan_marker_burst


def split_oracle(wire, marker, cap):
    chunks = wire.split(bytes([marker]))
    closed = chunks[1:-1]
    return MarkerScan(
        tuple(x for x in closed if 0 < len(x) <= cap),
        sum(len(x) > cap for x in closed),
        sum(not x for x in closed),
        len(chunks[0]),
        len(chunks[-1]) if len(chunks) > 1 else 0,
    )


def test_small_corpus_matches_independent_split_oracle():
    for n in range(8):
        for octets in product((0, 65, 66), repeat=n):
            wire = bytes(octets)
            for cap in (1, 2, 4):
                assert scan_marker_burst(wire, 0, cap) == split_oracle(wire, 0, cap)


@pytest.mark.parametrize(
    ("marker", "records", "cap", "oversize"),
    [
        (0, tuple(b"\x4b" + bytes([v]) * 74 for v in (65, 66, 67)), 75, 1),
        (0x7E, tuple(bytes([v]) * 74 for v in (65, 66, 67)), 148, 0),
    ],
)
def test_internal_marker_deletion_with_shared_and_separate_boundaries(
    marker, records, cap, oversize
):
    flag = bytes([marker])
    shared = flag + flag.join(records) + flag
    separate = b"".join(flag + body + flag for body in records)

    for wire, policy in ((shared, True), (separate, False)):
        assert len(wire) == delimited_burst_octets(
            [len(body) for body in records], share_boundaries=policy
        )
        assert scan_marker_burst(wire, marker, cap).candidates == records

    # Remove each internal boundary byte once. Initial and final markers
    # remain intact. The body identity oracle is deliberately independent
    # of candidate segmentation, and is not a real check-byte verifier.
    for i in [j for j, v in enumerate(shared) if v == marker and 0 < j < len(shared) - 1]:
        report = scan_marker_burst(shared[:i] + shared[i + 1 :], marker, cap)
        assert report.oversized_closed == oversize
        assert report.incomplete_tail_octets == 0
        assert sum(body in records for body in report.candidates) == 1
        if not oversize:
            assert sorted(map(len, report.candidates)) == [74, 148]

    for i in [j for j, v in enumerate(separate) if v == marker and 0 < j < len(separate) - 1]:
        report = scan_marker_burst(separate[:i] + separate[i + 1 :], marker, cap)
        assert report.candidates == records
        assert report.oversized_closed == 0
        assert report.incomplete_tail_octets == 0


def test_inserted_marker_creates_candidates_not_oracle_verified_records():
    a, b, c = (b"\x4b" + bytes([v]) * 74 for v in (65, 66, 67))
    flag = b"\x00"
    wire = flag + flag.join((a, b[:20], b[20:], c)) + flag
    report = scan_marker_burst(wire, 0, 75)
    assert report.candidates == (a, b[:20], b[20:], c)
    assert tuple(body for body in report.candidates if body in (a, b, c)) == (a, c)
    assert report.oversized_closed == 0


def test_oversize_through_next_marker_and_incomplete_tail_are_distinct():
    wire = b"junk\x00" + b"x" * 10000 + b"\x00ok\x00" + b"x" * 10001
    assert scan_marker_burst(wire, 0, 2) == MarkerScan((b"ok",), 1, 0, 4, 10001)
    assert scan_marker_burst(b"ab", 0, 1) == MarkerScan((), 0, 0, 2, 0)
    assert scan_marker_burst(b"\x00\x00", 0, 1) == MarkerScan((), 0, 1, 0, 0)


@pytest.mark.parametrize(("marker", "cap"), [(True, 1), (-1, 1), (256, 1), (0, 0), (0, True)])
def test_invalid_parameters(marker, cap):
    with pytest.raises(ValueError):
        scan_marker_burst(b"", marker, cap)
