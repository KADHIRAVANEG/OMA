import pytest

from oma.optical_coupon_io import replay


def data():
    setup = {
        "regime": "one batch",
        "wavelength_pm": 850000,
        "launch": "L-1",
        "collection": "C-1",
        "reference_planes": "fibre-to-fibre",
    }
    return {
        "short": {"setup": setup, "trace": "s", "length_mm": [50, 50], "loss_mdb": [1100, 1300]},
        "long": {"setup": setup, "trace": "l", "length_mm": [150, 150], "loss_mdb": [1400, 1600]},
        "coupling": None,
        "assume_passive_slope": False,
        "spacing_plan": None,
        "holdout": None,
    }


def test_replay_does_not_conflate_unavailable_and_explicit_zero() -> None:
    case = data()
    out = replay(case)
    assert out["propagation_contrast_mdb"] is None
    assert out["slope"]["status"] == "unavailable"
    with pytest.raises(ValueError, match="boolean"):
        replay({**case, "assume_passive_slope": 1})
    with pytest.raises(ValueError, match="integer pair"):
        bad = {**case, "long": {**case["long"], "length_mm": [150, True]}}
        replay(bad)


def test_nominal_positive_slope_and_assumed_passivity_are_not_evidence() -> None:
    from fractions import Fraction
    from pathlib import Path

    from oma.pilot_replay_suite import load_json

    fixture = Path("docs/research/optical-coupon-loss-synthetic.json")
    out = replay(load_json(fixture))
    assert out["propagation_contrast_mdb"] == [-50, 650]
    assert out["slope"]["raw_mdb_per_mm"] == (Fraction(-1, 2), Fraction(13, 2))
    assert out["slope"]["restricted_mdb_per_mm"] == (0, Fraction(13, 2))
    assert out["slope"]["status"] == "positive_not_established"
    assert out["minimum_spacing_mm"] == 175
    assert out["intermediate_check"] == {"residual_mdb": (275, 925), "status": "outside_tolerance"}
