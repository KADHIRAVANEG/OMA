"""Read one IPv4 UDP diagnostic from retained Linux proc text, not a live socket."""

import re


def read_rcvbuf_errors(snmp_text: str) -> int | None:
    """Return the namespace's Udp:RcvbufErrors reading, or None if unsupported."""
    rows = [line.split()[1:] for line in snmp_text.splitlines() if line.split()[:1] == ["Udp:"]]
    if not rows:
        return None
    if len(rows) != 2:
        raise ValueError("expected one Udp header and one Udp values row")
    keys, values = rows
    if not keys or len(keys) != len(values) or len(set(keys)) != len(keys):
        raise ValueError("Udp header and values do not define unique aligned fields")
    if any(re.fullmatch(r"[0-9]+", value) is None for value in values):
        raise ValueError("Udp values must be nonnegative decimal integers")
    if "RcvbufErrors" not in keys:
        return None
    return int(values[keys.index("RcvbufErrors")])
