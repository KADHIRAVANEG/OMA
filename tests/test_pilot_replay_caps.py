import pytest

from oma.pilot_replay_caps import replay_capacity


def test_thirty_seconds_exceeds_both_software_limits() -> None:
    report = replay_capacity(800_000_000, 30_000_000, 1448)
    assert report.minimum_unique_datagrams == 2_071_824
    assert report.minimum_raw_hex_bytes == 6_099_449_856
    assert report.sender_limit_exceeded
    assert report.raw_limit_exceeded


def test_byte_and_attempt_limits_are_separate() -> None:
    before = replay_capacity(800_000_000, 82_507, 1448)
    after = replay_capacity(800_000_000, 82_508, 1448)
    assert (before.minimum_unique_datagrams, after.minimum_unique_datagrams) == (5698, 5699)
    assert not before.raw_limit_exceeded
    assert after.raw_limit_exceeded and not after.sender_limit_exceeded
    assert not replay_capacity(800_000_000, 1_448_000, 1448).sender_limit_exceeded
    assert replay_capacity(800_000_000, 1_448_001, 1448).sender_limit_exceeded


def test_csv_header_exceeds_budget_when_hex_alone_uses_every_byte() -> None:
    # Eight useful bytes plus 24 framing bytes give 64 hex chars per row.
    result = replay_capacity(16_777_216, 1_000_000, 8)
    assert result.minimum_raw_hex_bytes == result.raw_bundle_byte_limit
    assert result.raw_limit_exceeded


def test_invalid_inputs_are_not_implicitly_zero_or_valid_sizes() -> None:
    with pytest.raises(ValueError, match="positive integer"):
        replay_capacity(True, 1, 1448)
    with pytest.raises(ValueError, match="framed useful size"):
        replay_capacity(1, 1, 1449)
