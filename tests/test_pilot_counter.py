import pytest

from oma.pilot_counter import difference_without_wrap


def test_nonwrapping_difference_remains_integer_at_large_offsets():
    assert difference_without_wrap(2**72, 2**72 + 1).events == 1


def test_nonwrapping_decline_is_not_a_negative_event_count():
    result = difference_without_wrap(10, 4)
    assert (result.status, result.events) == ("inconsistent", None)


def test_nonwrapping_limit_is_inclusive_and_independent():
    assert difference_without_wrap(4, 9, known_max=5).events == 5
    assert difference_without_wrap(4, 9, known_max=4).events is None
    assert difference_without_wrap(4, 4, known_max=0).events == 0


@pytest.mark.parametrize("value", [-1, True, 2.0])
def test_malformed_counter_value_rejected(value):
    with pytest.raises(ValueError, match="nonnegative integer"):
        difference_without_wrap(value, 10)
