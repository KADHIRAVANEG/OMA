from fractions import Fraction

import pytest

from oma.copper_through import Expected, PortMap, Sample, matches, passivity_witness, sdd21

_MATRIX = (
    (0, 0, 800000, 400000),
    (0, 0, 400000, 800000),
    (800000, 400000, 0, 0),
    (400000, 800000, 0, 0),
)


def sample(*, imaginary=False, matrix=_MATRIX):
    return Sample(
        16_000_000_000,
        tuple(tuple((0, x) if imaginary else (x, 0) for x in row) for row in matrix),
    )


def test_coherent_common_mode_exposes_what_single_port_and_signed_through_miss():
    s = sample()
    for k in range(4):
        result = passivity_witness(s, tuple((int(i == k), 0) for i in range(4)), 0)
        assert result.observed_power_ratio == Fraction(4, 5)
        assert not result.contradicts_passivity

    differential = ((1, 0), (-1, 0), (0, 0), (0, 0))
    assert passivity_witness(s, differential, 0).observed_power_ratio == Fraction(4, 25)
    assert matches(sdd21(s, PortMap((1, 2), (3, 4))), Expected(s.frequency_hz, (400000, 0), 0))

    common = ((1, 0), (1, 0), (0, 0), (0, 0))
    result = passivity_witness(s, common, 0)
    assert result.observed_power_ratio == Fraction(36, 25)
    assert result.contradicts_passivity


def test_bounded_matrix_error_and_strict_threshold():
    common = ((1, 0), (1, 0), (0, 0), (0, 0))
    s = sample()
    assert passivity_witness(s, common, 49_999).contradicts_passivity
    boundary = passivity_witness(s, common, 50_000)
    assert boundary.uncertainty_adjusted_limit == boundary.observed_power_ratio
    assert not boundary.contradicts_passivity


def test_complex_phase_rotation_and_true_through_control():
    imaginary = sample(imaginary=True)
    common = ((0, 1), (0, 1), (0, 0), (0, 0))
    assert passivity_witness(imaginary, common, 0).observed_power_ratio == Fraction(36, 25)
    unity = ((0, 0, 1000000, 0), (0, 0, 0, 1000000), (1000000, 0, 0, 0), (0, 1000000, 0, 0))
    result = passivity_witness(sample(matrix=unity), ((1, 2), (3, 4), (5, 6), (7, 8)), 0)
    assert result.observed_power_ratio == 1
    assert not result.contradicts_passivity


@pytest.mark.parametrize("error", [-1, True, 1.0])
def test_invalid_error_bound(error):
    with pytest.raises(ValueError, match="error bound"):
        passivity_witness(sample(), ((1, 0), (0, 0), (0, 0), (0, 0)), error)


def test_invalid_excitation():
    for incident in ((), ((1, 0),) * 3, ((1,),) * 4, ((True, 0),) * 4):
        with pytest.raises(ValueError, match="four integer"):
            passivity_witness(sample(), incident, 0)
    with pytest.raises(ValueError, match="nonzero"):
        passivity_witness(sample(), ((0, 0),) * 4, 0)
