"""Independent complete-record P1 decoder and same-body framing replay.

Neither reference is a transport implementation or a physical measurement.
"""

import argparse
import json
import struct
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from oma.link_framing_reference import hdlc_escape_octets
from oma.link_p1 import encode_record


@dataclass(frozen=True)
class DecodedRecord:
    epoch: int
    sequence: int
    payload: bytes


def _independent_crc(data: bytes) -> int:
    """MSB-first polynomial state, explicitly reflecting each input octet."""
    state = 0xFFFFFFFF
    for octet in data:
        for i in range(8):
            top = ((state >> 31) ^ (octet >> i)) & 1
            state = (state << 1) & 0xFFFFFFFF
            if top:
                state ^= 0x04C11DB7
    reflected = sum(((state >> i) & 1) << (31 - i) for i in range(32))
    return reflected ^ 0xFFFFFFFF


def decode_complete(wire: bytes) -> DecodedRecord:
    """Independent offline decoder for one intact, explicitly delimited record.

    It deliberately does not import the production scanner, decoder, FCS or
    field constants. A structurally valid record does not establish receipt.
    """
    if type(wire) is not bytes or not 20 <= len(wire) <= 83:
        raise ValueError("complete wire length")
    if wire[0] != 0 or wire[-1] != 0 or 0 in wire[1:-1]:
        raise ValueError("wire markers")
    # Independently consume code blocks as an iterator (all P1 blocks < 255).
    remaining = iter(wire[1:-1])
    blocks: list[bytes] = []
    for code in remaining:
        block = bytearray()
        for _ in range(code - 1):
            value = next(remaining, None)
            if value is None:
                raise ValueError("truncated COBS block")
            block.append(value)
        blocks.append(bytes(block))
    decoded = b"\0".join(blocks)
    if not 17 <= len(decoded) <= 80:
        raise ValueError("decoded length")
    header, payload, check = decoded[:12], decoded[12:-4], decoded[-4:]
    if int.from_bytes(check, "little") != _independent_crc(header + payload):
        raise ValueError("FCS")
    version, kind, declared, epoch, sequence = struct.unpack(">BBHII", header)
    if (version, kind) != (1, 1) or declared != len(payload):
        raise ValueError("record fields")
    if epoch == 0 or sequence > 255:
        raise ValueError("epoch or sequence range")
    return DecodedRecord(epoch, sequence, payload)


def _quoted_wire(body: bytes, accm: int) -> bytes:
    """Explicit flag/byte-quote reference using the same decoded body."""
    output = bytearray([0x7E])
    for octet in body:
        if octet in (0x7D, 0x7E) or (octet < 32 and (accm >> octet) & 1):
            output.extend([0x7D, octet ^ 0x20])
        else:
            output.append(octet)
    output.append(0x7E)
    return bytes(output)


def _unquote_wire(wire: bytes) -> bytes:
    result = bytearray()
    source = iter(wire[1:-1])
    for octet in source:
        result.append(next(source) ^ 0x20 if octet == 0x7D else octet)
    return bytes(result)


@dataclass(frozen=True)
class FramingRow:
    length: int
    pattern: str
    p1_octets: int
    minimum_quote_octets: int
    all_low32_quote_octets: int


def evaluate() -> list[FramingRow]:
    """320 declared synthetic records, not a sampled workload distribution."""
    rows = []
    epoch = 0x01020304
    for length in range(1, 65):
        patterns = {
            "zero": bytes(length),
            "ff": b"\xff" * length,
            "ramp": bytes(range(length)),
            "alternate_zero_flag": bytes(0 if i % 2 == 0 else 0x7E for i in range(length)),
            "arithmetic": bytes((i * 37 + length * 11) % 256 for i in range(length)),
        }
        for name, payload in patterns.items():
            sequence = length - 1
            wire = encode_record(epoch, sequence, payload)
            if decode_complete(wire) != DecodedRecord(epoch, sequence, payload):
                raise ValueError("independent decode differs from declared input")
            body = struct.pack(">BBHII", 1, 1, length, epoch, sequence) + payload
            body += _independent_crc(body).to_bytes(4, "little")
            quoted = []
            for accm in (0, 0xFFFFFFFF):
                frame = _quoted_wire(body, accm)
                if _unquote_wire(frame) != body or len(frame) != 2 + hdlc_escape_octets(
                    body, accm=accm
                ):
                    raise ValueError("quote reference disagreement")
                quoted.append(len(frame))
            rows.append(FramingRow(length, name, len(wire), quoted[0], quoted[1]))
    return rows


def report() -> dict[str, object]:
    rows = evaluate()
    return {
        "scope": "synthetic in-memory matched-body byte accounting; not measured throughput",
        "epoch": "01020304",
        "sequence": "payload_length - 1",
        "markers": "two separate delimiters per record in each arm",
        "rows": [
            {
                "payload_octets": row.length,
                "pattern": row.pattern,
                "p1_octets": row.p1_octets,
                "minimum_quote_octets": row.minimum_quote_octets,
                "all_low32_quote_octets": row.all_low32_quote_octets,
            }
            for row in rows
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.write_bytes((json.dumps(report(), indent=2) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
