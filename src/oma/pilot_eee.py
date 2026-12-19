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


@dataclass(frozen=True)
class Run:
    capture: str
    meter_scope: str
    segments: tuple[Segment, ...]
    start_us: int
    stop_us: int
    before_us: int
    after_us: int
    witness_complete: bool | None
    before: tuple[PortState, ...]
    after: tuple[PortState, ...]

    def __post_init__(self) -> None:
        if not all(isinstance(x, str) and x.strip() for x in (self.capture, self.meter_scope)):
            raise ValueError("capture ID and meter scope must be declared")
        if any(
            type(x) is not int for x in (self.start_us, self.stop_us, self.before_us, self.after_us)
        ):
            raise ValueError("capture times must be integers")
        if self.stop_us <= self.start_us:
            raise ValueError("energy window must have positive duration")
        if type(self.witness_complete) is not bool and self.witness_complete is not None:
            raise ValueError("transition evidence flag must be boolean or unknown")
        validate_roster(self.segments)

    def exclusions(self, max_bracket_us: int) -> tuple[str, ...]:
        if type(max_bracket_us) is not int or max_bracket_us < 0:
            raise ValueError("bracket limit must be a nonnegative integer")
        reasons = []
        if not (
            0 <= self.start_us - self.before_us <= max_bracket_us
            and 0 <= self.after_us - self.stop_us <= max_bracket_us
        ):
            reasons.append("snapshots_do_not_tightly_bracket_window")
        if self.witness_complete is not True:
            reasons.append("missing_stable_link_and_setting_witness")
        required = {p for s in self.segments for p in (s.endpoint_a, s.endpoint_b)}
        for label, rows in (("before", self.before), ("after", self.after)):
            names = {row.endpoint for row in rows}
            if names != required or len(rows) != len(names):
                reasons.append(f"{label}:port_roster_mismatch")
        return tuple(reasons)


@dataclass(frozen=True)
class RunScreen:
    states: tuple[tuple[str, str], ...] = ()
    reasons: tuple[str, ...] = ()


def screen(run: Run, max_bracket_us: int) -> RunScreen:
    """Certify only the recorded link profile, not link activity."""
    reasons = list(run.exclusions(max_bracket_us))
    if reasons:
        return RunScreen(reasons=tuple(reasons))
    before = {row.endpoint: row for row in run.before}
    after = {row.endpoint: row for row in run.after}
    states = []
    for s in sorted(run.segments, key=lambda row: row.role):
        a, b = before[s.endpoint_a], before[s.endpoint_b]
        if a.state != after[a.endpoint].state or b.state != after[b.endpoint].state:
            reasons.append(f"{s.role}:state_changed_between_snapshots")
            continue
        status = operational_pair(a, b)
        if status in {"unknown", "conflicting"}:
            reasons.append(f"{s.role}:{status}")
            continue
        if status == "not_applicable" and (
            s.applicability_source is None
            or (a.administrative, b.administrative) != ("not_applicable", "not_applicable")
        ):
            reasons.append(f"{s.role}:applicability_not_established")
            continue
        states.append((s.role, status))
    return RunScreen(tuple(states), tuple(reasons))


@dataclass(frozen=True)
class PairScreen:
    status: str
    left: RunScreen
    right: RunScreen
    mismatched_roles: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()


def compare(left: Run, right: Run, *, max_bracket_us: int) -> PairScreen:
    """Compare effective EEE by role; a mismatch leaves only a bundle comparison."""
    a, b = screen(left, max_bracket_us), screen(right, max_bracket_us)
    reasons = []
    if left.capture == right.capture:
        reasons.append("capture_reused")
    if left.meter_scope != right.meter_scope:
        reasons.append("meter_scope_mismatch")
    if {s.role for s in left.segments} != {s.role for s in right.segments}:
        reasons.append("port_roles_mismatch")
    if reasons or a.reasons or b.reasons:
        return PairScreen("insufficient_evidence", a, b, reasons=tuple(reasons))
    resolved = dict(b.states)
    changes = tuple(role for role, status in a.states if resolved[role] != status)
    if changes:
        return PairScreen("implementation_bundle_only", a, b, changes)
    return PairScreen("same_observed_operational_profile", a, b)
