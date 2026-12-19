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


@dataclass(frozen=True)
class Segment:
    role: str
    endpoint_a: str
    endpoint_b: str
    applicability_source: str | None = None

    def __post_init__(self) -> None:
        labels = (self.role, self.endpoint_a, self.endpoint_b)
        if any(not isinstance(v, str) or not v.strip() for v in labels):
            raise ValueError("segment role and endpoints must be declared")
        if self.endpoint_a == self.endpoint_b:
            raise ValueError("segment endpoints must differ")
        if self.applicability_source is not None and (
            not isinstance(self.applicability_source, str) or not self.applicability_source.strip()
        ):
            raise ValueError("applicability evidence must name a source")


def validate_roster(segments: tuple[Segment, ...]) -> None:
    roles = {s.role for s in segments}
    ports = [p for s in segments for p in (s.endpoint_a, s.endpoint_b)]
    if not segments or len(roles) != len(segments) or len(set(ports)) != len(ports):
        raise ValueError("roster requires unique roles and endpoint assignments")
