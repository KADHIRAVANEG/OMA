import pytest

from oma.pilot_counter import difference_modulo, difference_without_wrap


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


def test_one_wrap_can_be_resolved_with_an_independent_bound():
    assert difference_modulo(250, 3, width_bits=8, known_max=9).events == 9
    assert difference_modulo(250, 3, width_bits=8, known_max=8).status == "inconsistent"


def test_increase_or_no_change_do_not_disprove_full_wrap():
    assert difference_modulo(10, 15, width_bits=8, known_max=260).events == 5
    assert difference_modulo(10, 15, width_bits=8, known_max=261).status == "ambiguous"
    assert difference_modulo(15, 15, width_bits=8, known_max=256).status == "ambiguous"
    assert difference_modulo(15, 15, width_bits=8, known_max=None).events is None


def test_width_is_checked_before_wrap_arithmetic():
    with pytest.raises(ValueError, match="does not fit"):
        difference_modulo(256, 0, width_bits=8, known_max=10)
