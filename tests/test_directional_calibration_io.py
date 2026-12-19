import pytest

from oma.directional_calibration_io import replay


def test_replay_rejects_duplicate_fields_even_when_top_level_is_missing_fields():
    with pytest.raises(ValueError, match="duplicate field: evidence"):
        replay(b'{"evidence":"hardware","evidence":"synthetic"}')


def test_replay_rejects_a_measured_evidence_label():
    raw = b'{"evidence":"measured","plan":{},"samples":[],"holdout":{}}'
    with pytest.raises(ValueError, match="only synthetic"):
        replay(raw)
