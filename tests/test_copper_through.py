from dataclasses import replace

import pytest

from oma.copper_through import Evidence, PortMap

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
