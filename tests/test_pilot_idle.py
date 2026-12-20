from dataclasses import replace

import pytest

from oma.pilot_idle import IdleWindow

WINDOW = IdleWindow(
    "idle-1", "epoch1", "copper path", ("switch A uplink", "switch B uplink"), 10, 20
)


def test_declared_path_and_power_window() -> None:
    with pytest.raises(ValueError, match="distinct"):
        replace(WINDOW, endpoints=("A", "A"))
    with pytest.raises(ValueError, match="identity"):
        replace(WINDOW, epoch="")
    with pytest.raises(ValueError, match="half-open"):
        replace(WINDOW, start_us=20)
