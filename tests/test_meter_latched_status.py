import pytest

from oma.meter_latched_status import WT310E_ELEMENT1_CURRENT_PEAK_OVER, IssuedRead, mask_seen


def test_readiness_bit_does_not_replace_full_reply():
    flag = WT310E_ELEMENT1_CURRENT_PEAK_OVER
    assert flag == 256
    assert not mask_seen(1, flag)
    assert mask_seen(257, flag)
    with pytest.raises(ValueError, match="raw integer"):
        mask_seen(True, flag)


def test_lost_reply_is_not_a_retained_zero():
    assert IssuedRead("q", "logger", 1, 2, None).raw is None
    assert IssuedRead("q", "logger", 1, 2, 0).raw == 0
    with pytest.raises(ValueError, match="retained integer"):
        IssuedRead("q", "logger", 1, 2, False)
