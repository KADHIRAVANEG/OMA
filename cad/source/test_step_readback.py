"""Independent synthetic STEP negatives for the dimensional readback gate."""

from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopoDS import TopoDS_Compound
from verify_step import ROOT, SolidWitness, expected_solids, matches, read_solids, verify, witness


def reject(path: Path, label: str) -> None:
    # The former validity-and-count gate would pass this actual STEP.
    if len(read_solids(path)) != 20:
        raise AssertionError("Negative control did not preserve 20 valid solids")
    try:
        verify(path, False)
    except ValueError as exc:
        print(f"PASS: {label} rejected: {exc}")
    else:
        raise AssertionError(f"Invalid geometry accepted: {label}")


def main() -> None:
    assembly = ROOT / "cad/step/prototype-assembly.step"
    exploded = ROOT / "cad/step/prototype-exploded.step"
    reject(exploded, "exploded file substituted for assembled file")

    # Real geometric negative: make an otherwise identical board with a
    # displaced first mounting bore. Same board bbox, volume and solid count.
    original = read_solids(assembly)
    expected = expected_solids(False)["PCB"]
    indices = [i for i, solid in enumerate(original) if matches(expected, witness(solid))]
    if len(indices) != 1:
        raise AssertionError("Expected one original PCB")
    board = BRepPrimAPI_MakeBox(80, 50, 1.6).Shape()
    for x, y in ((3.25, 3), (77, 3), (3, 47), (77, 47)):
        cutter = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, -1), gp_Dir(0, 0, 1)), 1.6, 4)
        board = BRepAlgoAPI_Cut(board, cutter.Shape()).Shape()
    # Preserve all other solids from the actual exported assembly.
    original[indices[0]] = board
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    for solid in original:
        builder.Add(compound, solid)
    with TemporaryDirectory() as directory:
        path = Path(directory) / "relocated-hole.step"
        writer = STEPControl_Writer()
        if (
            writer.Transfer(compound, STEPControl_AsIs) != IFSelect_RetDone
            or writer.Write(str(path)) != IFSelect_RetDone
        ):
            raise AssertionError("Could not export negative control")
        # The shape with the shifted hole still matches the PCB bounding
        # box and volume, to the digital tolerance, after STEP readback.
        # Omitting cylindrical centers from the signature would accept it.
        stripped = SolidWitness(expected.bounds, expected.volume)
        candidates = []
        for solid in read_solids(path):
            observed = witness(solid)
            if matches(stripped, SolidWitness(observed.bounds, observed.volume)):
                candidates.append(observed)
        if len(candidates) != 1 or matches(expected, candidates[0]):
            raise AssertionError("Negative control did not isolate bore position")
        reject(path, "first mounting bore moved 0.25 mm with equal bbox and volume")


if __name__ == "__main__":
    main()
