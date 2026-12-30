"""Independent F1 application-byte and exact-service controls."""

import struct
from types import SimpleNamespace

import pytest

from oma.fabric_f1 import (
    REQUEST,
    RESULT,
    Expected,
    ReceiptBook,
    Record,
    StreamDecoder,
    direct,
    encode,
    mapped,
)


def roster():
    return tuple(
        Expected(
            Record(
                REQUEST,
                selector,
                0x01020000 + index * 256 + length,
                bytes((37 * i + 11 * length + index) % 256 for i in range(length)),
            ),
            tag,
        )
        for index, (selector, tag) in enumerate(((0x0102, 0xA1), (0x0304, 0xB2)))
        for length in range(1, 65)
    )


def oracle(kind, selector, correlation, body):
    return struct.pack(">BBHIH", 1, kind, selector, correlation, len(body)) + body


def decode_parts(kind, parts):
    stream = StreamDecoder(kind)
    records = []
    for part in parts:
        stream.feed(part, records.append)
        assert stream.pending_octets <= 75
    return records, stream.end()


def test_literal_vectors():
    request = Record(REQUEST, 0x0102, 0x01020304, b"\x00")
    result = Record(RESULT, 0x0102, 0x01020304, b"\xa1\x00")
    assert encode(request).hex() == "0101010201020304000100"
    assert encode(result).hex() == "01020102010203040002a100"
    assert direct(request) == mapped(request) == result


def test_independent_matched_roster_all_splits_and_wire_totals():
    intended = roster()
    books = [ReceiptBook(intended), ReceiptBook(intended)]
    totals = [0, 0, 0]
    splits = 0
    requests = []
    responses = []
    for entry in intended:
        req = entry.request
        request_bytes = oracle(1, req.selector, req.correlation, req.payload)
        response_body = bytes([entry.tag]) + req.payload
        expected_result = Record(RESULT, req.selector, req.correlation, response_body)
        response_bytes = oracle(2, req.selector, req.correlation, response_body)
        assert encode(req) == request_bytes
        assert encode(expected_result) == response_bytes
        requests.append(request_bytes)
        responses.append(response_bytes)
        totals[0] += len(req.payload)
        totals[1] += len(request_bytes)
        totals[2] += len(response_bytes)
        for arm, book in zip((direct, mapped), books, strict=True):
            decoded, end = decode_parts(REQUEST, [request_bytes])
            assert end == "ended" and decoded == [req]
            result = arm(decoded[0])
            assert result == expected_result
            assert encode(result) == response_bytes
            receipts, end = decode_parts(RESULT, [response_bytes])
            assert end == "ended" and receipts == [result]
            wrong_tag = 0xB2 if entry.tag == 0xA1 else 0xA1
            assert (
                book.observe(
                    Record(RESULT, req.selector, req.correlation, bytes([wrong_tag]) + req.payload)
                )
                == "oracle_mismatch"
            )
            assert book.observe(receipts[0]) == "unique"
            assert book.observe(receipts[0]) == "duplicate"

        for kind, blob, record in (
            (REQUEST, request_bytes, req),
            (RESULT, response_bytes, expected_result),
        ):
            for cut in range(len(blob) + 1):
                assert decode_parts(kind, [blob[:cut], b"", blob[cut:]]) == ([record], "ended")
                splits += 1
    assert totals == [4160, 5440, 5568]
    assert splits == 11264
    assert all(book.unique == 128 and book.missing == 0 for book in books)
    assert decode_parts(REQUEST, [b"".join(requests)]) == (
        [entry.request for entry in intended],
        "ended",
    )
    decoded, end = decode_parts(RESULT, [b"".join(responses)])
    assert end == "ended" and len(decoded) == 128
    book = ReceiptBook(intended)
    assert all(book.observe(record) == "unique" for record in reversed(decoded))


@pytest.mark.parametrize("kind,body", [(REQUEST, b"x"), (RESULT, b"\xa1x")])
def test_truncations_and_invalid_headers(kind, body):
    blob = oracle(kind, 0x0102, 0x01020304, body)
    for cut in range(1, len(blob)):
        assert decode_parts(kind, [blob[:cut]]) == ([], "truncated")
    other = RESULT if kind == REQUEST else REQUEST
    upper_plus_one = 65 if kind == REQUEST else 66
    for index, value in ((0, 2), (1, 3), (1, other), (8, 1), (9, 0), (9, upper_plus_one)):
        invalid = blob[:index] + bytes([value]) + blob[index + 1 :]
        assert decode_parts(kind, [invalid]) == ([], "invalid_header")
    assert decode_parts(kind, []) == ([], "ended")


def test_prior_delivery_survives_invalid_successor_at_every_split():
    req = Record(REQUEST, 0x0102, 0x01020304, b"\x00")
    good = encode(req)
    bad = b"\x02" + good[1:]
    burst = good + bad + good
    for cut in range(len(burst) + 1):
        decoder = StreamDecoder(REQUEST)
        delivered = []
        decoder.feed(burst[:cut], delivered.append)
        if decoder.terminal is None:
            decoder.feed(b"", delivered.append)
            decoder.feed(burst[cut:], delivered.append)
        assert delivered == [req]
        assert decoder.end() == "invalid_header"
        assert decoder.pending_octets == 0
        with pytest.raises(RuntimeError):
            decoder.feed(good, delivered.append)


def test_unknown_selector_and_independent_mismatch():
    unknown = Record(REQUEST, 0xFFFF, 42, b"x")
    assert direct(unknown) is None and mapped(unknown) is None
    first = roster()[0]
    request = first.request
    book = ReceiptBook((first,))
    for wrong in (
        Record(RESULT, request.selector, 42, b"\xa1x"),
        Record(RESULT, 0x0304, request.correlation, b"\xa1" + request.payload),
        Record(RESULT, request.selector, request.correlation, b"\xa1x"),
        request,
    ):
        assert book.observe(wrong) in ("unexpected_id", "oracle_mismatch")
    assert book.missing == 1
    with pytest.raises(ValueError):
        ReceiptBook((first, first))
    with pytest.raises(ValueError):
        ReceiptBook(())
    with pytest.raises(ValueError):
        ReceiptBook((first,) * 257)


def test_bounds_and_callback_failure_are_fail_closed():
    for args in (
        (REQUEST, 65536, 1, b"x"),
        (REQUEST, 1, -1, b"x"),
        (REQUEST, 1, 1, b""),
        (REQUEST, 1, 1, b"x" * 65),
        (RESULT, 1, 1, b"x"),
        (RESULT, 1, 1, b"x" * 66),
    ):
        with pytest.raises(ValueError):
            Record(*args)
    stream = StreamDecoder(RESULT)
    result = Record(RESULT, 0x0102, 1, b"\xa1" + b"x" * 64)
    blob = encode(result)
    stream.feed(blob[:-1], lambda _: pytest.fail("incomplete"))
    assert stream.pending_octets == 74

    def fail(_):
        raise ValueError("fixture callback failure")

    with pytest.raises(ValueError, match="fixture callback failure"):
        stream.feed(blob[-1:] + blob, fail)
    assert stream.end() == "delivery_failed"


def test_unsigned_correlation_boundary_literals_and_reverse_receipts():
    fields = (
        (0, "00000000"),
        (0x7FFFFFFF, "7fffffff"),
        (0x80000000, "80000000"),
        (0x80000001, "80000001"),
        (0xFFFFFFFF, "ffffffff"),
    )
    entries = tuple(Expected(Record(REQUEST, 0x0102, value, b"\x00"), 0xA1) for value, _ in fields)
    book = ReceiptBook(entries)
    for (value, field), entry in zip(reversed(fields), reversed(entries), strict=True):
        request_blob = bytes.fromhex("01010102" + field + "000100")
        result_blob = bytes.fromhex("01020102" + field + "0002a100")
        expected = Record(RESULT, 0x0102, value, b"\xa1\x00")
        assert encode(entry.request) == request_blob and encode(expected) == result_blob
        assert decode_parts(REQUEST, [request_blob]) == ([entry.request], "ended")
        assert decode_parts(RESULT, [result_blob]) == ([expected], "ended")
        assert direct(entry.request) == mapped(entry.request) == expected
        assert book.observe(expected) == "unique"
    for value, field in reversed(fields):
        records, terminal = decode_parts(RESULT, [bytes.fromhex("01020102" + field + "0002a100")])
        assert terminal == "ended" and records[0].correlation == value
        assert book.observe(records[0]) == "duplicate"
    assert book.unique == 5 and book.missing == 0
    with pytest.raises(ValueError):
        Record(REQUEST, 0x0102, 2**32, b"x")


def test_full_selector_domain_cannot_credit_undeclared_endpoint():
    # Independent literal fixture pairs; do not derive them from the route map.
    valid = {(0x0102, 0xA1), (0x0304, 0xB2)}
    accepted = set()
    for selector in range(2**16):
        request = Record(REQUEST, selector, 42, b"x")
        direct_result, mapped_result = direct(request), mapped(request)
        assert direct_result == mapped_result
        for tag in (0xA1, 0xB2):
            result = Record(RESULT, selector, 42, bytes([tag]) + b"x")
            if (selector, tag) in valid:
                book = ReceiptBook((Expected(request, tag),))
                assert book.observe(result) == "unique"
                assert direct_result == result
                accepted.add((selector, tag))
            else:
                with pytest.raises(ValueError, match="declared selector/tag"):
                    Expected(request, tag)
                assert direct_result != result
        if selector not in (0x0102, 0x0304):
            assert direct_result is None
    assert accepted == valid


def test_unknown_result_cannot_reuse_known_correlation_to_credit_service():
    request = Record(REQUEST, 0x0102, 42, b"x")
    book = ReceiptBook((Expected(request, 0xA1),))
    assert book.observe(Record(RESULT, 0xFFFF, 42, b"\xa1x")) == "oracle_mismatch"
    assert book.observe(Record(RESULT, 0x0102, 42, b"\xb2x")) == "oracle_mismatch"
    assert book.unique == 0 and book.missing == 1
    assert book.observe(Record(RESULT, 0x0102, 42, b"\xa1x")) == "unique"


def test_roster_and_receipt_types_cannot_bypass_declared_validation():
    mutable_request = SimpleNamespace(kind=REQUEST, selector=0x0102, correlation=42, payload=b"x")
    # A duck-typed mutable request once passed Expected, then changed
    # selector after validation, allowing an undeclared result as unique.
    with pytest.raises(ValueError, match="declared selector/tag"):
        Expected(mutable_request, 0xA1)
    unknown = Record(REQUEST, 0xFFFF, 42, b"x")
    assert direct(unknown) is None and mapped(unknown) is None
    with pytest.raises(ValueError, match="validated Expected"):
        ReceiptBook((SimpleNamespace(request=unknown, tag=0xA1),))

    class RecordSubclass(Record):
        pass

    class ExpectedSubclass(Expected):
        pass

    with pytest.raises(ValueError, match="declared selector/tag"):
        Expected(RecordSubclass(REQUEST, 0x0102, 42, b"x"), 0xA1)
    entry = Expected(Record(REQUEST, 0x0102, 42, b"x"), 0xA1)
    with pytest.raises(ValueError, match="validated Expected"):
        ReceiptBook((ExpectedSubclass(entry.request, entry.tag),))
    book = ReceiptBook((entry,))
    duck_result = SimpleNamespace(kind=RESULT, selector=0x0102, correlation=42, payload=b"\xa1x")
    with pytest.raises(ValueError, match="validated Record"):
        book.observe(duck_result)
    with pytest.raises(ValueError, match="validated Record"):
        book.observe(RecordSubclass(RESULT, 0x0102, 42, b"\xa1x"))
    assert book.unique == 0 and book.missing == 1
    assert book.observe(Record(RESULT, 0xFFFF, 42, b"\xa1x")) == "oracle_mismatch"
    assert book.observe(Record(RESULT, 0x0102, 42, b"\xa1x")) == "unique"
