from dataclasses import replace
from fractions import Fraction

import pytest

from oma.copper_through import (
    Evidence,
    Expectation,
    Expected,
    PortMap,
    Sample,
    check_grid,
    matches,
    mode_entry,
    sdd21,
    signature,
)

EVIDENCE = Evidence(
    "artifact",
    "observed connector map",
    "calibrated fixture",
    "declared planes",
    "through",
    (50000,) * 4,
)


def test_declared_port_identity_and_reference_plane() -> None:
    assert PortMap((1, 2), (3, 4)).far == (3, 4)
    with pytest.raises(ValueError, match="distinct"):
        PortMap((1, 2), (2, 4))
    with pytest.raises(ValueError, match="distinct"):
        PortMap((True, 2), (3, 4))
    with pytest.raises(ValueError, match="impedances"):
        replace(EVIDENCE, references_mohm=(50000, 50000, 50000, 75000))
    with pytest.raises(ValueError, match="identities"):
        replace(EVIDENCE, port_map_source="")


def ideal() -> Sample:
    matrix = tuple(
        tuple((1_000_000, 0) if (r - c) % 4 == 2 else (0, 0) for c in range(4)) for r in range(4)
    )
    return Sample(100_000_000, matrix)


def test_phasor_samples_are_complete_and_explicitly_complex() -> None:
    s = ideal()
    with pytest.raises(ValueError, match="matrix"):
        replace(s, matrix_ppm=s.matrix_ppm[:3])
    with pytest.raises(ValueError, match="integer"):
        replace(s, frequency_hz=False)
    row = ((True, 0),) + s.matrix_ppm[0][1:]
    with pytest.raises(ValueError, match="integer pair"):
        replace(s, matrix_ppm=(row, *s.matrix_ppm[1:]))


def test_exact_control_demonstrates_mispair_and_reversed_polarity() -> None:
    s = ideal()
    assert sdd21(s, PortMap((1, 2), (3, 4))) == (1000000, 0)
    assert sdd21(s, PortMap((1, 3), (2, 4))) == (0, 0)
    assert sdd21(s, PortMap((1, 2), (4, 3))) == (-1000000, 0)
    assert mode_entry(s, (3, 4), (1, 2), output="c", incident="d") == (0, 0)


def test_direction_and_conversion_remain_separate_for_asymmetric_phasors() -> None:
    s = Sample(
        8,
        (
            ((40, 2), (0, 0), (0, 0), (0, 0)),
            ((0, 0),) * 4,
            ((93, -20), (0, 0), (0, 0), (0, 0)),
            ((0, 0), (30, 1), (0, 0), (0, 0)),
        ),
    )
    mapping = PortMap((1, 2), (3, 4))
    out = signature(s, mapping)
    assert out.sdd21 == (Fraction(123, 2), Fraction(-19, 2))
    assert out.sdd11 == (20, 1)
    assert out.scd21 == (Fraction(63, 2), Fraction(-21, 2))
    assert sdd21(s, PortMap(mapping.far, mapping.near)) == (0, 0)


def test_known_delay_checks_the_complex_value_not_only_magnitude() -> None:
    e = Expected(8, (0, -850000), 5)
    assert matches((Fraction(3), Fraction(-849996)), e)
    assert not matches((Fraction(0), Fraction(850000)), e)
    with pytest.raises(ValueError, match="reject a zero"):
        replace(e, tolerance_ppm=850000)


def test_control_cannot_define_its_own_expectation_or_move_reference_planes() -> None:
    e = Expectation("independent predicted response", "through", "declared planes", 50000)
    e.require_compatible(EVIDENCE)
    for bad in (
        replace(e, basis=EVIDENCE.export),
        replace(e, planes="shifted"),
        replace(e, fixture="other"),
        replace(e, reference_mohm=75000),
    ):
        with pytest.raises(ValueError, match="separate basis"):
            bad.require_compatible(EVIDENCE)


def test_exact_frequency_roster_does_not_interpolate_missing_controls() -> None:
    e = Expectation("independent", "through", "declared planes", 50000)
    mapping = PortMap((1, 2), (3, 4))
    s = ideal()
    first = Expected(s.frequency_hz, (1000000, 0), 0)
    second = replace(first, frequency_hz=s.frequency_hz + 1)
    report = check_grid(EVIDENCE, e, mapping, (first, second), (s,))
    assert tuple(x.state for x in report) == ("compatible", "missing")
    assert report[1].observed is None
    with pytest.raises(ValueError, match="declared frequency"):
        check_grid(EVIDENCE, e, mapping, (first,), (replace(s, frequency_hz=s.frequency_hz + 1),))
    with pytest.raises(ValueError, match="once"):
        check_grid(EVIDENCE, e, mapping, (first,), (s, s))
    with pytest.raises(ValueError, match="unique control grid"):
        check_grid(EVIDENCE, e, mapping, (first, first), (s,))
