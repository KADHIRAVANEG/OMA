from fractions import Fraction

import pytest

from oma.fec_error_exposure import screen_known_errors


def rs_example(offsets: tuple[int, ...]):
    return screen_known_errors(
        codewords=8,
        symbols_per_word=528,
        bits_per_symbol=10,
        correction_radius=7,
        bit_offsets=offsets,
    )


def test_equal_bit_error_fraction_can_have_three_different_symbol_exposures():
    one_symbol = rs_example(tuple(range(8)))
    eight_symbols_one_word = rs_example(tuple(10 * i for i in range(8)))
    eight_words = rs_example(tuple(5280 * i for i in range(8)))
    assert {
        s.raw_bit_error_fraction for s in (one_symbol, eight_symbols_one_word, eight_words)
    } == {Fraction(1, 5280)}
    assert (
        one_symbol.incorrect_symbols,
        one_symbol.nonzero_within_radius,
        one_symbol.beyond_radius,
    ) == (1, 1, 0)
    assert (
        eight_symbols_one_word.incorrect_symbols,
        eight_symbols_one_word.nonzero_within_radius,
        eight_symbols_one_word.beyond_radius,
    ) == (8, 0, 1)
    assert (
        eight_words.incorrect_symbols,
        eight_words.nonzero_within_radius,
        eight_words.beyond_radius,
    ) == (8, 8, 0)


def test_exact_radius_and_logical_boundary_not_serial_burst_guess():
    offsets = tuple(10 * i for i in range(7))
    assert rs_example(offsets).nonzero_within_radius == 1
    assert rs_example(offsets + (70,)).beyond_radius == 1
    assert rs_example((5279, 5280)).affected_codeword_symbols == ((0, 1), (1, 1))
    assert rs_example((5279, 5278)).incorrect_symbols == 1
    assert rs_example(()).clean_codewords == 8


@pytest.mark.parametrize("offsets", [(-1,), (42240,), (True,), (1, 1), (1.0,)])
def test_reject_unknown_or_duplicate_locations(offsets):
    with pytest.raises(ValueError):
        rs_example(offsets)


@pytest.mark.parametrize("radius", [-1, 528, True])
def test_invalid_radius(radius):
    with pytest.raises(ValueError, match="radius"):
        screen_known_errors(
            codewords=8,
            symbols_per_word=528,
            bits_per_symbol=10,
            correction_radius=radius,
            bit_offsets=(),
        )
