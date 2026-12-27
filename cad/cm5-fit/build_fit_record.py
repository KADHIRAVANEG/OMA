"""Printable blank CM5 four-post measurement record (optional ReportLab)."""

import argparse
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from oma.cm5_orientation import MOUNTS


def render(output: Path) -> None:
    pdf = canvas.Canvas(str(output), pagesize=(297 * mm, 210 * mm), invariant=1)
    pdf.setTitle("OMA CM5IO Rev 2 - blank mechanical fit record")
    pdf.setAuthor("OMA Research")
    pdf.scale(mm, mm)
    pdf.setLineWidth(0.2)

    def text(x, y, value, size=3.1, bold=False):
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        pdf.drawString(x, y, value)

    def field(x, y, label, end):
        text(x, y, label, 3.0, True)
        start = x + pdf.stringWidth(label, "Helvetica-Bold", 3.0) + 2
        pdf.line(start, y - 0.7, end, y - 0.7)

    def row(y, label, detail=""):
        text(15, y, label, 3.0, True)
        for x, choice in ((111, "Yes"), (129, "No"), (146, "Not checked")):
            pdf.rect(x, y - 0.5, 3, 3, stroke=1, fill=0)
            text(x + 4.4, y, choice, 2.8)
        text(180, y, detail, 2.8)
        pdf.line(207, y - 0.7, 282, y - 0.7)

    text(15, 196, "OMA / CM5IO REV 2", 3.4, True)
    text(15, 188, "Four-post mechanical fit record", 6.5, True)
    text(
        15,
        181,
        "Blank worksheet for a future unpowered, unforced fit. "
        "Not a drilling template or a fit certificate.",
        3.4,
    )
    pdf.line(15, 177, 282, 177)
    field(15, 170, "Case revision / ID:", 137)
    field(150, 170, "Gauge / print ID:", 282)
    field(15, 163, "Instrument / uncertainty basis:", 137)
    field(150, 163, "Material / slicer profile ID:", 282)
    field(15, 156, "Date / evidence log:", 137)
    field(150, 156, "Actual shaft / case fastener ID:", 282)
    field(15, 149, "Gauge XY frame / datum:", 137)
    field(150, 149, "Chassis XY frame / datum:", 282)
    text(
        15,
        142,
        "MEASUREMENTS - integer micrometres; record uncertainty, never assume zero.",
        3.3,
        True,
    )
    text(
        15,
        136,
        "Outer bound requires form evidence, not largest passing plug. "
        "Passage Y/N/U = yes/no/unknown. Unknown numeric fields stay blank.",
        3.1,
    )

    widths = (19, 39, 18, 25, 39, 18, 25, 22, 62)
    headings = (
        ("Mount ID",),
        ("Hole center", "(x, y)"),
        ("Hole", "radial err"),
        ("Hole outer", "diam upper"),
        ("Pin center", "(x, y)"),
        ("Pin", "radial err"),
        ("Shaft diam", "lower"),
        ("Passage", "Y/N/U"),
        ("Form / measurement evidence ID",),
    )
    x0, top, header_height, row_height = 15, 131, 11, 12
    bottom = top - header_height - 4 * row_height
    x = x0
    for width, heading in zip(widths, headings, strict=True):
        pdf.line(x, top, x, bottom)
        for i, label in enumerate(heading):
            text(x + 1.7, top - 4.1 - 3.6 * i, label, 2.8, True)
        x += width
    pdf.line(x, top, x, bottom)
    for y in (
        top,
        top - header_height,
        *(top - header_height - i * row_height for i in range(1, 5)),
    ):
        pdf.line(x0, y, x, y)
    mounts = [m for m in MOUNTS if m.chassis_mount]
    assert len(mounts) == 4
    for i, mount in enumerate(mounts):
        y = top - header_height - i * row_height - 6.8
        text(x0 + 2, y, f"{mount.paper_id}/{mount.vendor_id}", 3.2, True)

    text(
        15,
        66,
        "INDEPENDENT OBSERVATIONS - mark Yes / No / Not checked; retain evidence ID.",
        3.3,
        True,
    )
    row(59, "Top face, front-left witness and case ID confirmed", "Evidence:")
    row(51, "All four intended posts align together, no preload", "Evidence:")
    row(43, "Plate seats without visible lift / rocking", "Evidence:")
    row(35, "Connector / ribbon / button access checked separately", "Evidence:")
    field(15, 26, "Screen result / obstruction / unknown:", 137)
    field(150, 26, "Outstanding evidence / next action:", 282)
    pdf.line(15, 21, 282, 21)
    text(
        15,
        15,
        "Passage and checks are separate. Unknown bounds withhold numerical verdict. "
        "Even no obstruction is not proof of fit.",
        2.9,
        True,
    )
    text(
        15,
        10,
        "Use the nominal orientation card and existing pitch/vertical-clearance guides. "
        "No PCB, thermal or electrical release.",
        2.9,
    )
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
