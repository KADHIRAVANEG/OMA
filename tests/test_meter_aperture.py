import pytest

from oma.meter_aperture import Span, intersection


def test_half_open_geometry_retains_signed_clock_coordinates():
    assert intersection(Span(-5, 5), Span(0, 8)) == Span(0, 5)
    assert intersection(Span(-5, 5), Span(5, 8)) is None
    assert Span(-5, 5).duration_us == 10
    with pytest.raises(ValueError, match="start must precede end"):
        Span(5, 5)
    with pytest.raises(ValueError, match="timestamps must be integer"):
        Span(False, 1)
