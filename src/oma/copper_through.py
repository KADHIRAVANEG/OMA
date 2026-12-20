"""Exact offline sanity checks for a declared equal-reference four-port control."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal


@dataclass(frozen=True)
class PortMap:
    """One-based physical port order, positive conductor then negative conductor."""

    near: tuple[int, int]
    far: tuple[int, int]

    def __post_init__(self) -> None:
        ports = self.near + self.far
        if len(self.near) != 2 or len(self.far) != 2:
            raise ValueError("expected an ordered pair on each end")
        if any(type(x) is not int for x in ports) or set(ports) != {1, 2, 3, 4}:
            raise ValueError("the physical map must cover four distinct ports")


@dataclass(frozen=True)
class Evidence:
    """Declared export lineage, not inferred from a file extension or matrix ordering."""

    export: str
    port_map_source: str
    calibration: str
    planes: str
    fixture: str
    references_mohm: tuple[int, int, int, int]

    def __post_init__(self) -> None:
        if any(
            not x.strip()
            for x in (
                self.export,
                self.port_map_source,
                self.calibration,
                self.planes,
                self.fixture,
            )
        ):
            raise ValueError("all evidence identities are required")
        if (
            len(self.references_mohm) != 4
            or len(set(self.references_mohm)) != 1
            or any(type(x) is not int or x <= 0 for x in self.references_mohm)
        ):
            raise ValueError("control requires equal positive real reference impedances")


@dataclass(frozen=True)
class Sample:
    """One untransformed single-ended matrix: output row, incident column, ppm."""

    frequency_hz: int
    matrix_ppm: tuple[tuple[tuple[int, int], ...], ...]

    def __post_init__(self) -> None:
        if type(self.frequency_hz) is not int or self.frequency_hz <= 0:
            raise ValueError("frequency must be positive integer hertz")
        if len(self.matrix_ppm) != 4 or any(len(row) != 4 for row in self.matrix_ppm):
            raise ValueError("require a complete complex 4x4 matrix")
        if any(
            len(z) != 2 or any(type(x) is not int for x in z)
            for row in self.matrix_ppm
            for z in row
        ):
            raise ValueError("each matrix element is a real/imaginary integer pair")


def mode_entry(
    sample: Sample,
    output_pair: tuple[int, int],
    incident_pair: tuple[int, int],
    *,
    output: Literal["d", "c"],
    incident: Literal["d", "c"],
) -> tuple[Fraction, Fraction]:
    """Bilinear orthonormal combination, in ppm; equal real references only."""
    for pair in (output_pair, incident_pair):
        if (
            len(pair) != 2
            or len(set(pair)) != 2
            or any(type(p) is not int or not 1 <= p <= 4 for p in pair)
        ):
            raise ValueError("invalid physical pair")
    if output not in ("d", "c") or incident not in ("d", "c"):
        raise ValueError("invalid mode")
    terms = [
        (1 if i == 0 or output == "c" else -1) * (1 if j == 0 or incident == "c" else -1)
        for i in range(2)
        for j in range(2)
    ]
    entries = [sample.matrix_ppm[r - 1][c - 1] for r in output_pair for c in incident_pair]
    return (
        Fraction(sum(z[0] * w for z, w in zip(entries, terms, strict=True)), 2),
        Fraction(sum(z[1] * w for z, w in zip(entries, terms, strict=True)), 2),
    )


def sdd21(sample: Sample, mapping: PortMap) -> tuple[Fraction, Fraction]:
    return mode_entry(sample, mapping.far, mapping.near, output="d", incident="d")


@dataclass(frozen=True)
class Signature:
    sdd21: tuple[Fraction, Fraction]
    sdd11: tuple[Fraction, Fraction]
    scd21: tuple[Fraction, Fraction]


def signature(sample: Sample, mapping: PortMap) -> Signature:
    """Separate forward differential, reflected differential, and converted common mode."""
    return Signature(
        sdd21(sample, mapping),
        mode_entry(sample, mapping.near, mapping.near, output="d", incident="d"),
        mode_entry(sample, mapping.far, mapping.near, output="c", incident="d"),
    )


@dataclass(frozen=True)
class Expected:
    frequency_hz: int
    sdd21_ppm: tuple[int, int]
    tolerance_ppm: int

    def __post_init__(self) -> None:
        if type(self.frequency_hz) is not int or self.frequency_hz <= 0:
            raise ValueError("expected a positive frequency")
        if len(self.sdd21_ppm) != 2 or any(type(x) is not int for x in self.sdd21_ppm):
            raise ValueError("invalid expected phasor")
        if self.sdd21_ppm == (0, 0):
            raise ValueError("zero is not an informative through control")
        if type(self.tolerance_ppm) is not int or self.tolerance_ppm < 0:
            raise ValueError("nonnegative integer tolerance required")
        if self.tolerance_ppm**2 >= sum(x * x for x in self.sdd21_ppm):
            raise ValueError("tolerance must reject a zero through")


def error_squared_ppm(observed: tuple[Fraction, Fraction], expected: Expected) -> Fraction:
    x, y = observed
    a, b = expected.sdd21_ppm
    return (x - a) ** 2 + (y - b) ** 2


def matches(observed: tuple[Fraction, Fraction], expected: Expected) -> bool:
    """Closed complex-plane tolerance, not magnitude-only insertion loss."""
    return error_squared_ppm(observed, expected) <= expected.tolerance_ppm**2


@dataclass(frozen=True)
class Expectation:
    """Independent declared reference for the expected known-through response."""

    basis: str
    fixture: str
    planes: str
    reference_mohm: int

    def require_compatible(self, evidence: Evidence) -> None:
        if (
            not self.basis.strip()
            or self.basis == evidence.export
            or self.fixture != evidence.fixture
            or self.planes != evidence.planes
            or type(self.reference_mohm) is not int
            or self.reference_mohm != evidence.references_mohm[0]
        ):
            raise ValueError("expected phasors need a separate basis and matching reference setup")


@dataclass(frozen=True)
class Result:
    frequency_hz: int
    state: Literal["compatible", "mismatch", "missing"]
    observed: Signature | None
    error_squared_ppm: Fraction | None


def check_grid(
    evidence: Evidence,
    expectation: Expectation,
    mapping: PortMap,
    expected: tuple[Expected, ...],
    samples: tuple[Sample, ...],
) -> tuple[Result, ...]:
    """Compare only named frequency points, with no interpolation or nearest match."""
    expectation.require_compatible(evidence)
    grid = tuple(x.frequency_hz for x in expected)
    acquired = {x.frequency_hz: x for x in samples}
    if not grid or any(a >= b for a, b in zip(grid, grid[1:], strict=False)):
        raise ValueError("expected an increasing unique control grid")
    if len(acquired) != len(samples) or not acquired.keys() <= set(grid):
        raise ValueError("observation must occur once at a declared frequency")
    out = []
    for target in expected:
        hz = target.frequency_hz
        if hz not in acquired:
            out.append(Result(hz, "missing", None, None))
        else:
            observed = signature(acquired[hz], mapping)
            dist = error_squared_ppm(observed.sdd21, target)
            state: Literal["compatible", "mismatch"] = (
                "compatible" if matches(observed.sdd21, target) else "mismatch"
            )
            out.append(Result(hz, state, observed, dist))
    return tuple(out)
