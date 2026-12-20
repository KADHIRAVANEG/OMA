"""Offline identity checks for a planned two-switch Gigabit comparison."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class End:
    """Physical terminating switch, port, insertion type and explicit module token."""

    switch: str
    port: str
    kind: Literal["cage", "native"]
    module: str | None

    def __post_init__(self) -> None:
        if not self.switch.strip() or not self.port.strip():
            raise ValueError("physical switch and port IDs are required")
        if self.kind not in ("cage", "native"):
            raise ValueError("unknown interface kind")
        if self.kind == "cage" and (self.module is None or not self.module.strip()):
            raise ValueError("plug-in interface requires an identified module")
        if self.kind == "native" and self.module is not None:
            raise ValueError("native interface cannot claim a plug-in module")

    @property
    def location(self) -> tuple[str, str]:
        return self.switch, self.port


@dataclass(frozen=True)
class Link:
    """Ordered A and B switch sides, one installed path token and medium."""

    medium: Literal["copper", "fiber"]
    left: End
    right: End
    link: str

    def __post_init__(self) -> None:
        if not self.link.strip() or self.medium not in ("copper", "fiber"):
            raise ValueError("media kind and path identity are required")
        if self.left.switch == self.right.switch:
            raise ValueError("comparison requires two distinct switches")
        if self.left.module is not None and self.left.module == self.right.module:
            raise ValueError("the two active modules cannot share one identity")
