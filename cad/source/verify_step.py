"""Check STEP interchange against review geometry, not fabrication tolerances."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

ROOT = Path(__file__).resolve().parents[2]
# Numerical readback thresholds only; not mechanical acceptance tolerances.
POSITION_TOL_MM = 1e-5
VOLUME_TOL_MM3 = 1e-4


@dataclass(frozen=True)
class SolidWitness:
    bounds: tuple[float, ...]
    volume: float
    cylinders: tuple[tuple[float, float, float], ...] = ()


def matches(expected: SolidWitness, actual: SolidWitness) -> bool:
    def close(a, b, tol):
        return math.isclose(a, b, rel_tol=0, abs_tol=tol)

    if not (
        all(
            close(a, b, POSITION_TOL_MM)
            for a, b in zip(expected.bounds, actual.bounds, strict=True)
        )
        and close(expected.volume, actual.volume, VOLUME_TOL_MM3)
        and len(expected.cylinders) == len(actual.cylinders)
    ):
        return False
    remaining = list(actual.cylinders)
    for target in expected.cylinders:
        indices = [
            i
            for i, candidate in enumerate(remaining)
            if all(close(a, b, POSITION_TOL_MM) for a, b in zip(target, candidate, strict=True))
        ]
        if len(indices) != 1:
            return False
        remaining.pop(indices[0])
    return True


def read_solids(path: Path):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or reader.TransferRoots() <= 0:
        raise ValueError(f"Could not transfer STEP: {path.name}")
    shape = reader.OneShape()
    if not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError(f"Invalid BRep: {path.name}")
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    solids = []
    while explorer.More():
        solids.append(explorer.Current())
        explorer.Next()
    return solids


def witness(solid) -> SolidWitness:
    bounds = Bnd_Box()
    # Kernel geometry, not a potentially stale triangulated mesh.
    BRepBndLib.AddOptimal_s(solid, bounds, False, False)
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, props)
    cylinders = []
    faces = TopExp_Explorer(solid, TopAbs_FACE)
    while faces.More():
        surface = BRepAdaptor_Surface(TopoDS.Face_s(faces.Current()))
        if surface.GetType() == GeomAbs_Cylinder:
            cylinder = surface.Cylinder()
            axis = cylinder.Axis().Direction()
            if not (
                abs(axis.X()) <= POSITION_TOL_MM
                and abs(axis.Y()) <= POSITION_TOL_MM
                and abs(abs(axis.Z()) - 1) <= POSITION_TOL_MM
            ):
                raise ValueError("Nonvertical cylindrical face")
            location = cylinder.Location()
            cylinders.append((location.X(), location.Y(), cylinder.Radius()))
        faces.Next()
    return SolidWitness(bounds.Get(), props.Mass(), tuple(sorted(cylinders)))


def expected_solids(exploded: bool) -> dict[str, SolidWitness]:
    board = json.loads((ROOT / "hardware/prototype/design.json").read_text())["board"]
    report = json.loads((ROOT / "docs/verification/mechanical.json").read_text())
    w, h, t = (board[k] for k in ("width_mm", "height_mm", "thickness_mm"))
    holes = board["mounting_holes_mm"]
    radius = board["mounting_drill_mm"] / 2
    expected = {
        "PCB": SolidWitness(
            (0, 0, 0, w, h, t),
            (w * h - len(holes) * math.pi * radius**2) * t,
            tuple(sorted((x, y, radius) for x, y in holes)),
        )
    }
    for ref, (x, y, z, a, b, c) in report["body_boxes"].items():
        z += 20 if exploded else 0
        expected[ref] = SolidWitness((x, y, z, x + a, y + b, z + c), a * b * c)
    for i, (x, y) in enumerate(holes, 1):
        # Standoff review model: fixed 6 mm OD/height, 3.2 mm ID.
        expected[f"Support{i}"] = SolidWitness(
            (x - 3, y - 3, -6, x + 3, y + 3, 0),
            math.pi * (3**2 - 1.6**2) * 6,
            ((x, y, 1.6), (x, y, 3)),
        )
    if len(expected) != 20:
        raise ValueError("Review geometry no longer contains the expected 20 solids")
    return expected


def verify(path: Path, exploded: bool) -> None:
    expected = expected_solids(exploded)
    actual = [witness(s) for s in read_solids(path)]
    if len(actual) != len(expected):
        raise ValueError(f"{path.name}: wrong solid count {len(actual)}")
    # Match each reviewed signature once, regardless of STEP enumeration order.
    for ref, target in expected.items():
        indices = [i for i, candidate in enumerate(actual) if matches(target, candidate)]
        if len(indices) != 1:
            raise ValueError(f"{path.name}: {ref} geometry matches {len(indices)} solids")
        actual.pop(indices[0])
    print(f"PASS: {path.name}: 20 solids, bounds, volume and cylinder-axis readback")


def main() -> None:
    for name, exploded in (("prototype-assembly", False), ("prototype-exploded", True)):
        verify(ROOT / "cad/step" / f"{name}.step", exploded)


if __name__ == "__main__":
    main()
