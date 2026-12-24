"""Produce the original monochrome A4 operator card (reportlab build dependency).

Run with PYTHONPATH=src from repository root, or use an installed OMA package.
This is an annotated 1:1 nominal fit gauge, not a drill/fabrication drawing.
"""

import argparse
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from oma.cm5_orientation import (
    CORNER_RADIUS_UM,
    HEIGHT_UM,
    HOLE_DIAMETER_UM,
    MOUNTS,
    WIDTH_UM,
)


def render(output: Path) -> None:
    pdf = canvas.Canvas(str(output), pagesize=(297 * mm, 210 * mm), invariant=1)
    pdf.setTitle("OMA CM5IO Rev 2 - orientation and clearance card")
    pdf.setAuthor("OMA Research")
    pdf.scale(mm, mm)

    def text(x, y, value, size=3.0, bold=False):
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        pdf.drawString(x, y, value)

    def line(x1, y1, x2, y2):
        pdf.line(x1, y1, x2, y2)

    pdf.setLineWidth(0.25)
    text(15, 195, "OMA / CM5IO REV 2", 3.4, True)
    text(15, 187, "Orientation and clearance card", 6.7, True)
    text(15, 180, "A4 landscape - print at Actual size (100%). Do not mirror or fit to page.", 3.5)
    line(15, 175, 282, 175)

    # Exact geometry at one mm per PDF millimetre.
    bx, by = 18, 57
    pdf.roundRect(bx, by, WIDTH_UM / 1000, HEIGHT_UM / 1000, CORNER_RADIUS_UM / 1000)
    for datum in MOUNTS:
        x = bx + datum.x_um / 1000
        y = by + datum.y_um / 1000
        pdf.setDash([] if datum.chassis_mount else [0.9, 0.6])
        pdf.circle(x, y, HOLE_DIAMETER_UM / 2000, fill=0)
        pdf.setDash([])
        # Keep labels inside board away from close edge and adjacent holes.
        label = f"{datum.paper_id}/{datum.vendor_id}"
        if datum.paper_id == "1":
            text(x + 3.5, y - 0.8, label, 2.65)
        elif datum.paper_id in ("2", "4"):
            text(x + 3.4, y - 0.8, label, 2.65)
        else:
            text(x + 3.3, y + 0.7, label, 2.65)
    text(bx + 20, by + 69, "REAR - power button near left; ribbon slot", 3.1, True)
    text(bx + 20, by + 64, "Not a connector cut-out drawing", 2.9)
    text(bx + 80, by + 46, "TOP FACE", 6, True)
    text(bx + 80, by + 39, "Read text from component side.", 3.2)
    text(bx + 80, by + 33, "No mirror or half-turn.", 3.2)

    # Asymmetric removable paper/tape witness, deliberately not a cut/drill feature.
    p = pdf.beginPath()
    p.moveTo(bx + 9, by + 18)
    p.lineTo(bx + 15, by + 18)
    p.lineTo(bx + 9, by + 24)
    p.close()
    pdf.drawPath(p, fill=1, stroke=0)
    text(bx + 18, by + 22, "FRONT-LEFT WITNESS", 3.2, True)
    text(bx + 18, by + 17, "HDMI end of connector edge", 3.0)
    text(bx + 18, by + 12, "Paper mark only; not a hole.", 2.8)
    text(
        bx + 15,
        by - 6,
        "FRONT - HDMI pair at left; RJ45 / USB-A / J11 USB-C toward right",
        3.1,
        True,
    )
    text(bx + 15, by - 11, "Confirm case cut-outs before accepting any mount fit.", 2.9)

    # Right-hand operator checklist and physical scale reference.
    text(190, 164, "BEFORE ANY FIT CHECK", 3.8, True)
    text(190, 158, "Board Rev 2 / case revision: ___________", 3.1)
    text(190, 152, "Confirm top face and front-left corner.", 3.1)
    text(190, 146, "Check both width and height of square.", 3.1)
    pdf.rect(216, 89, 50, 50)
    text(221, 113, "50 x 50 mm", 4.2, True)
    text(220, 107, "Measure both axes", 3.0)
    text(190, 83, "If scale differs, reprint - do not resize STL.", 2.9)
    line(190, 78, 282, 78)
    text(190, 72, "SOLID = four case mounts", 3.1, True)
    text(190, 67, "3/H1, 4/H8, 7/H7, 8/H6", 3.0)
    text(190, 61, "DASHED = HAT accessory holes", 3.1, True)
    text(190, 56, "1/H2, 2/H4, 5/H3, 6/H5", 3.0)
    text(190, 50, "Do not use all eight as case posts.", 3.0)

    line(15, 37, 282, 37)
    text(15, 31, "NON-FORCED MECHANICAL CHECK", 3.6, True)
    text(
        15,
        25,
        "Mark the witness on the printed gauge with removable tape. "
        "Observe all four intended posts together.",
        3.1,
    )
    text(
        15,
        20,
        "Check through-holes at both faces; separately inspect rear button, "
        "ribbon path and unpowered plug approach.",
        3.1,
    )
    text(
        15,
        15,
        "Nominal 160 x 90 x 1.6 mm envelope only. "
        "No PCB, thermal, electrical or physical fit certification.",
        3.1,
        True,
    )
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
