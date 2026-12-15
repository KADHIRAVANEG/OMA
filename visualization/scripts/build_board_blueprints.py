"""Generate original, illustrative board drawings, not fabrication geometry.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
Coordinates below are drawing units, deliberately not millimeters.
"""

from html import escape
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "public" / "blueprints"


def generate(isometric: bool) -> str:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 800"'
        ' role="img" aria-labelledby="title desc"><title'
        ' id="title">Raspberry Pi CM5 carrier with proposed OMA optical'
        ' adapter</title><desc id="desc">Original illustrative board'
        " drawing. Component locations are schematic, not an exact"
        " Raspberry Pi PCB. Proposed bridge and separate optical adapter"
        " require engineering verification.</desc><defs><pattern"
        ' id="grid" width="24" height="24"'
        ' patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none"'
        ' stroke="#5181ac" stroke-width="0.5"'
        ' opacity="0.3"/></pattern><marker id="flow" viewBox="0 0 10 10"'
        ' refX="8" refY="5" markerWidth="6" markerHeight="6"'
        ' orient="auto-start-reverse"><path d="M1 1L9 5L1 9" fill="none"'
        ' stroke="#86f2ff" stroke-width="1.4"/></marker></defs><rect'
        ' width="1400" height="800" fill="#154678"/><rect x="24" y="24"'
        ' width="1352" height="752" fill="url(#grid)"'
        ' stroke="#9fc7ed"/><g font-family="Arial, sans-serif"'
        ' fill="#edf6ff"><text x="60" y="72" font-size="15">OMA /'
        " Raspberry Pi integration study</text>"
    ]

    def text(x, y, value, size=16, color="#edf6ff"):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{escape(value)}</text>'
        )

    text(60, 108, "CM5 carrier / optical extension", 28)
    text(
        60,
        140,
        ("Isometric" if isometric else "Top")
        + " view · CM5 / carrier concept · separate OMA adapter · not to scale",
        17,
    )
    parts.append('<path d="M60 164H1340" stroke="#9fc7ed"/>')

    def point(x, y, z=0):
        return (
            (120 + x * 0.98 + y * 0.62, 450 - x * 0.24 + y * 0.56 - z * 0.75)
            if isometric
            else (130 + x * 1.15, 245 + y * 1.15 - z * 0.2)
        )

    def poly(coords, fill="none", stroke="#d5eaff", width=1.7):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
        parts.append(
            f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"'
            ' stroke-linejoin="round"/>'
        )

    def line(coords, color="#d5eaff", width=1.5, dash=""):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
        parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"'
            f' stroke-dasharray="{dash}" stroke-linejoin="round"/>'
        )

    def block(x, y, w, h, z=12):
        base = [point(x, y), point(x + w, y), point(x + w, y + h), point(x, y + h)]
        top = [point(x, y, z), point(x + w, y, z), point(x + w, y + h, z), point(x, y + h, z)]
        if isometric:
            poly([base[1], base[2], top[2], top[1]], "#194575")
            poly([base[2], base[3], top[3], top[2]], "#133c6a")
        poly(top, "#1c5289")
        return top

    def label(x, y, value):
        a, b = point(x, y, 14)
        parts.append(
            f'<text transform="translate({a:.1f} {b:.1f})'
            + (" skewY(-20)" if isometric else "")
            + f'" font-size="16" fill="#d5eaff">{escape(value)}</text>'
        )

    # Original carrier silhouette, with recognizable simplified board components.
    block(0, 0, 520, 330, 0)
    for x, y in [(18, 18), (502, 18), (18, 312), (502, 312)]:
        a, b = point(x, y)
        parts.append(
            f'<ellipse cx="{a}" cy="{b}" rx="7" ry="{4 if isometric else 7}" fill="none"'
            ' stroke="#d5eaff" stroke-width="2"/>'
        )
    for x, y, w, h in [(15, 40, 70, 65), (15, 125, 70, 65), (15, 210, 70, 92)]:
        block(x, y, w, h, 38)
        # Connector face / port cavities.
        for off in [12, 35]:
            line(
                [
                    point(x, y + off, 6),
                    point(x, y + off + 15, 6),
                    point(x, y + off + 15, 28),
                    point(x, y + off, 28),
                    point(x, y + off, 6),
                ]
            )
    block(142, 65, 200, 145, 9)
    block(172, 90, 78, 72, 18)
    block(268, 92, 51, 60, 14)
    label(181, 128, "SoC")
    label(269, 124, "RAM")
    label(155, 191, "CM5 module")
    for i in range(15):
        block(147 + i * 12, 64, 5, 6, 3)
        block(147 + i * 12, 205, 5, 6, 3)
    block(370, 42, 125, 34, 10)
    for row in range(2):
        for i in range(16):
            block(378 + i * 7, 48 + row * 14, 3, 3, 23)
    label(375, 97, "Header")
    for x in [158, 222]:
        block(x, 295, 47, 28, 14)
        line(
            [
                point(x + 5, 325, 3),
                point(x + 41, 325, 3),
                point(x + 41, 325, 10),
                point(x + 5, 325, 10),
            ]
        )
    block(96, 290, 39, 31, 18)
    for x, y in [(377, 145), (431, 170), (358, 245), (112, 92), (111, 175), (293, 245)]:
        block(x, y, 25, 29, 6)
        for i in range(3):
            block(x - 5, y + 5 + i * 7, 4, 3, 2)
            block(x + 26, y + 5 + i * 7, 4, 3, 2)
    for i in range(9):
        block(354 + i * 14, 300, 8, 12, 4)
    # Selected local traces are illustrative only.
    for i in range(5):
        line(
            [
                point(343, 115 + i * 9),
                point(365 + i * 7, 115 + i * 9),
                point(365 + i * 7, 125 + i * 9),
                point(395, 125 + i * 9),
            ],
            "#729fca",
            1,
        )

    # Separate adapter rather than invented integrated Pi optics.
    block(650, 60, 240, 220, 0)
    block(666, 148, 65, 65, 12)
    label(673, 181, "Bridge")
    block(775, 92, 91, 53, 32)
    block(775, 195, 91, 53, 32)
    label(783, 121, "TX")
    label(783, 224, "RX")
    for y in [105, 208]:
        block(865, y, 29, 26, 22)
    for y in [94, 239]:
        block(665, y, 25, 18, 7)
    for i in range(6):
        block(744, 158 + i * 7, 8, 4, 4)
    # Dashed electrical proposal between boards.
    line(
        [point(495, 58, 23), point(568, 58, 23), point(568, 180, 6), point(665, 180, 6)],
        "#d5eaff",
        2.5,
        "7 5",
    )
    # Optical fibers project away from adapter, using gentle curves.
    for y, dy in [(118, -20), (220, 50)]:
        a, b = point(895, y, 20)
        endx = min(1310, a + 140)
        parts.append(
            f'<path d="M{a} {b} C{a + 65} {b}, {endx - 60} {b + dy}, {endx} {b + dy}" fill="none"'
            ' stroke="#86f2ff" stroke-width="4" '
            + ('marker-end="url(#flow)"' if y == 118 else 'marker-start="url(#flow)"')
            + "/>"
        )

    def callout(anchor, tx, ty, number, name):
        ax, ay = point(*anchor)
        # Leaders stop outside the number marker, never through label text.
        elbow = tx + 26 if tx > ax else tx + 42
        line([(ax, ay), (elbow, ay), (elbow, ty)], "#99bad8", 1.2)
        parts.append(
            f'<circle cx="{ax}" cy="{ay}" r="3" fill="#d5eaff"/>'
            f'<circle cx="{tx}" cy="{ty}" r="18" fill="#154678"'
            ' stroke="#c0d8ed" stroke-width="1.5"/>'
        )
        parts.append(
            f'<text x="{tx}" y="{ty + 5}" text-anchor="middle" font-size="15"'
            f' fill="#edf6ff">{number:02d}</text>'
        )
        text(tx + 30, ty + 6, name, 18)

    if isometric:
        callout((145, 68, 9), 75, 222, 1, "CM5 module")
        callout((475, 58, 24), 640, 212, 2, "Electrical interface")
        callout((730, 210, 10), 875, 620, 3, "OMA bridge")
        callout((830, 110, 32), 1070, 212, 4, "Optical TX / RX")
        callout((895, 220, 20), 1070, 510, 5, "Fiber pair")
        text(260, 700, "Carrier reference", 20)
        text(895, 700, "Proposed OMA adapter", 20)
    else:
        callout((145, 68, 9), 75, 204, 1, "CM5 module")
        callout((450, 55, 24), 690, 204, 2, "Electrical interface")
        callout((730, 210, 10), 815, 664, 3, "OMA bridge")
        callout((830, 110, 32), 1090, 284, 4, "Optical TX / RX")
        callout((895, 220, 20), 1090, 624, 5, "Fiber pair")
        text(275, 664, "Carrier reference", 20)
    parts.append('<path d="M60 730H1340" stroke="#9fc7ed" stroke-width="0.8"/>')
    text(60, 758, "© 2026 Kadhiravan EG. All Rights Reserved.", 14)
    text(560, 758, "Illustrative placement / not to scale", 14)
    text(1070, 758, "OMA-INT-002 / " + ("ISO" if isometric else "TOP") + " / Rev A", 14)
    parts.append("</g></svg>")
    return "".join(parts)


if __name__ == "__main__":
    for name, iso in [("oma-pi-board-top.svg", False), ("oma-pi-board-isometric.svg", True)]:
        (OUTPUT / name).write_text(generate(iso))
