"""Exact offline sanity checks for a declared equal-reference four-port control."""

from dataclasses import dataclass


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
