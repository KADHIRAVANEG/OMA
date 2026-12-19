import pytest

from oma.meter_latched_status_io import replay


def test_partial_or_non_synthetic_records_are_not_accepted_by_cli_replay():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b'{"evidence":"bench","window":[0,2],"witness":{},"issued_reads":[]}')
