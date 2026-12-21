import json
import subprocess
import sys

import pytest

from oma.pilot_datagram_io import replay


@pytest.mark.parametrize(
    "schema,evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_strict_synthetic_document(schema: object, evidence: str) -> None:
    with pytest.raises(ValueError, match="integer|synthetic"):
        replay(
            dict(
                schema=schema,
                evidence=evidence,
                profile=None,
                sent=[],
                messages=[],
                collection_complete=False,
            )
        )


def test_replay_keeps_truncated_copy_out_of_the_unique_receipt() -> None:
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.pilot_datagram_io",
            "docs/research/pilot-datagram-synthetic.json",
        ],
        check=True,
        text=True,
        capture_output=True,
    )
    data = json.loads(run.stdout)
    assert data["accepted_observations"] == 2
    assert data["verified_datagrams"] == 4
    assert data["verified_unique_datagrams"] == 3
    assert data["verified_useful_bytes"] == 136
    assert data["coverage"] == "unresolved"
    assert data["unresolved"] == [["ambiguous-short-copy", "incomplete_payload"]]
