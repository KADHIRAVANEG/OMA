"""One-sided zero-event planning for independent, equal-exposure pilot units."""

from fractions import Fraction

MAX_UNITS = 10_000


def _probability(value: Fraction) -> None:
    if not isinstance(value, Fraction) or not 0 < value < 1:
        raise ValueError("probabilities must be exact fractions strictly between zero and one")


def _count(n: int) -> None:
    if type(n) is not int or not 1 <= n <= MAX_UNITS:
        raise ValueError(f"unit count must be between 1 and {MAX_UNITS}")


def excludes_target(n: int, target: Fraction, alpha: Fraction) -> bool:
    """At p=target, is seeing zero events no more likely than alpha?"""
    _count(n)
    _probability(target)
    _probability(alpha)
    return (1 - target) ** n <= alpha
