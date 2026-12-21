import pytest

from oma.pilot_baseline_io import replay


@pytest.mark.parametrize("v,e", [(True, "synthetic"), (2, "synthetic"), (1, "measured")])
def test_synthetic_only_replay(v: object, e: str) -> None:
    with pytest.raises(ValueError, match="synthetic schema"):
        replay(dict(schema=v, evidence=e, design=None, slots=[], paths=[], idle=[], meters=[]))
