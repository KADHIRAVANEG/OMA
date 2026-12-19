"""Screen negotiated Ethernet energy-saving settings, never idle residency or watts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PortState:
    endpoint: str
    administrative: str
    operational: str
    link_up: bool | None
    source: str

    def __post_init__(self) -> None:
        if not all(isinstance(s, str) and s.strip() for s in (self.endpoint, self.source)):
            raise ValueError("endpoint and observation source must be declared")
        if self.administrative not in {"on", "off", "unknown", "not_applicable"}:
            raise ValueError("invalid administrative state")
        if self.operational not in {"on", "off", "unknown", "not_applicable"}:
            raise ValueError("invalid operational state")
        if type(self.link_up) is not bool and self.link_up is not None:
            raise ValueError("link_up must be boolean or unknown")

    @property
    def state(self) -> tuple[str, str, bool | None]:
        return self.administrative, self.operational, self.link_up


def operational_pair(a: PortState, b: PortState) -> str:
    """Require both reports for one live Ethernet segment."""
    if a.endpoint == b.endpoint:
        raise ValueError("segment needs distinct endpoints")
    if a.link_up is not True or b.link_up is not True:
        return "unknown"
    if "unknown" in (a.operational, b.operational):
        return "unknown"
    if a.operational != b.operational:
        return "conflicting"
    if a.operational == "on" and {"off", "not_applicable"} & {a.administrative, b.administrative}:
        return "conflicting"
    return a.operational
