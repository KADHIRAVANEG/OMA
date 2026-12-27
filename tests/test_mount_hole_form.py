"""Synthetic hole-form control, not a printed-part measurement."""

from fractions import Fraction

from oma.mount_pitch import Center, Mount, Obstruction, screen_mount_pitch


def ellipse_boundary_max(a: int, b: int, radius: int, offset: int) -> Fraction:
    """Exact maximum normalized ellipse function on an offset disk boundary."""
    # x = offset + radius*cos(t), y = radius*sin(t); let c = cos(t).
    quadratic = Fraction(radius**2, a**2) - Fraction(radius**2, b**2)
    linear = Fraction(2 * offset * radius, a**2)
    constant = Fraction(offset**2, a**2) + Fraction(radius**2, b**2)
    candidates = [Fraction(-1), Fraction(1)]
    if quadratic < 0:
        vertex = -linear / (2 * quadratic)
        if -1 <= vertex <= 1:
            candidates.append(vertex)
    return max(quadratic * c**2 + linear * c + constant for c in candidates)


def pair(hole_upper: int) -> tuple[Mount, ...]:
    return (
        Mount("A", Center(0, 0), Center(0, 0), hole_upper, 2500),
        Mount("B", Center(58000, 0), Center(58300, 0), hole_upper, 2500),
    )


def test_round_plug_size_is_not_an_outer_enclosure_for_oval_hole():
    # Largest centered round plug equals twice the minor semiaxis; no larger
    # round plug could fit even when translated because its vertical span is too large.
    assert ellipse_boundary_max(1600, 1300, 1300, 0) == 1
    assert ellipse_boundary_max(1600, 1300, 1301, 0) > 1

    # Both pins fit at opposite 150 um offsets. The false circular premise
    # excludes that pose because it understates lateral clearance.
    assert ellipse_boundary_max(1600, 1300, 1250, 150) < 1
    assert ellipse_boundary_max(1600, 1300, 1250, -150) < 1
    assert ellipse_boundary_max(1600, 1300, 1250, 300) > 1
    assert screen_mount_pitch(pair(2600)) == (Obstruction(("A", "B"), "pin_pitch_larger"),)

    # The ideal oval is contained by a circle with diameter 3200. Its
    # optimistic envelope cannot reject this pitch; it does not prove fit.
    assert screen_mount_pitch(pair(3200)) == ()
