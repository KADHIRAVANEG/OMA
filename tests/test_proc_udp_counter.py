import pytest

from oma.proc_udp_counter import read_rcvbuf_errors


def test_receipt_counter_is_named_not_positional():
    assert (
        read_rcvbuf_errors(
            "UdpLite: InDatagrams\nUdpLite: 4\nUdp: RcvbufErrors InErrors\nUdp: 17 42\n"
        )
        == 17
    )
    assert read_rcvbuf_errors("Udp: InErrors RcvbufErrors\nUdp: 4 0\n") == 0


def test_missing_counter_is_not_clean_and_other_protocols_do_not_substitute():
    assert read_rcvbuf_errors("UdpLite: RcvbufErrors\nUdpLite: 3\n") is None
    assert read_rcvbuf_errors("Udp: InDatagrams InErrors\nUdp: 9 7\n") is None


@pytest.mark.parametrize(
    "text",
    [
        "Udp: InErrors RcvbufErrors\n",
        "Udp: RcvbufErrors RcvbufErrors\nUdp: 1 2\n",
        "Udp: RcvbufErrors InErrors\nUdp: 1\n",
        "Udp: RcvbufErrors\nUdp: -1\n",
        "Udp: RcvbufErrors\nUdp: 1\nUdp: 2\n",
    ],
)
def test_malformed_records_are_not_read_as_counter_values(text):
    with pytest.raises(ValueError):
        read_rcvbuf_errors(text)
