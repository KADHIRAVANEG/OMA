"""Count known error locations at a declared FEC symbol and codeword boundary.

This is a correction-radius screen for complete synthetic/known error masks,
not a Reed-Solomon encoder, decoder, interleaver or post-FEC BER estimator.
"""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class ErrorExposure:
    raw_code_bits: int
    incorrect_bits: int
    incorrect_symbols: int
    clean_codewords: int
    nonzero_within_radius: int
    beyond_radius: int
    affected_codeword_symbols: tuple[tuple[int, int], ...]

    @property
    def raw_bit_error_fraction(self) -> Fraction:
        return Fraction(self.incorrect_bits, self.raw_code_bits)


def screen_known_errors(
    *,
    codewords: int,
    symbols_per_word: int,
    bits_per_symbol: int,
    correction_radius: int,
    bit_offsets: tuple[int, ...],
) -> ErrorExposure:
    """Count unique wrong-bit locations in logical, deinterleaved codeword order.

    A nonzero word within the declared radius is within the mathematical
    error-only correction bound for a corresponding valid code. Beyond
    radius means correction is not guaranteed, not an observed decoder
    failure. No information about an actual waveform or payload outcome
    is inferred from the locations.
    """
    if any(type(n) is not int or n <= 0 for n in (codewords, symbols_per_word, bits_per_symbol)):
        raise ValueError("positive integer codeword geometry required")
    if type(correction_radius) is not int or not 0 <= correction_radius < symbols_per_word:
        raise ValueError("invalid correction radius")
    word_bits = symbols_per_word * bits_per_symbol
    total = codewords * word_bits
    if any(type(i) is not int or not 0 <= i < total for i in bit_offsets):
        raise ValueError("error offset outside declared logical codeword range")
    if len(set(bit_offsets)) != len(bit_offsets):
        raise ValueError("duplicate error locations")
    # Only affected words occupy storage, so omitted positions in the complete
    # supplied error mask do not need an array sized by all coded bits.
    word_symbols: dict[int, set[int]] = {}
    for i in bit_offsets:
        word, local = divmod(i, word_bits)
        word_symbols.setdefault(word, set()).add(local // bits_per_symbol)
    counts = tuple(sorted((word, len(symbols)) for word, symbols in word_symbols.items()))
    beyond = sum(n > correction_radius for _, n in counts)
    return ErrorExposure(
        raw_code_bits=total,
        incorrect_bits=len(bit_offsets),
        incorrect_symbols=sum(n for _, n in counts),
        clean_codewords=codewords - len(counts),
        nonzero_within_radius=len(counts) - beyond,
        beyond_radius=beyond,
        affected_codeword_symbols=counts,
    )
