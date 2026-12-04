# ruff: noqa: E501
# KiCad/SVG serialization records retain readable one-record-per-line formatting.
"""Original editable KiCad source generator. No fabrication outputs are produced.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from __future__ import annotations

import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[1]


def uid(name: str) -> str:
    return str(uuid5(NAMESPACE_URL, "oma/prototype/rev-a/" + name))


def physical_pads(kind: str) -> dict[str, tuple[float, float]]:
    if kind == "hfbr":
        return {
            "1": (0, 0),
            "2": (-2.54, 0),
            "3": (-5.08, 0),
            "4": (-7.62, 0),
            "5": (-7.62, 7.62),
            "8": (0, 7.62),
        }
    if kind == "dip8":
        return {str(i + 1): (0, i * 2.54) for i in range(4)} | {
            str(8 - i): (7.62, i * 2.54) for i in range(4)
        }
    if kind in ("header3", "terminal2"):
        return {str(i + 1): (0, i * 2.54) for i in range(3 if kind == "header3" else 2)}
    if kind == "sip3":
        return {str(i + 1): (i * 2.54, 0) for i in range(3)}
    if kind == "diode":
        return {"1": (2.15, 0), "2": (-2.15, 0)}
    if kind == "testpoint":
        return {"1": (0, 0)}
    pitch = {"resistor": 10.16, "capacitor": 2.54, "electrolytic": 2.0, "led": 2.54}[kind]
    return {"1": (0, 0), "2": (pitch, 0)}


def body_box(kind: str) -> tuple[float, float, float, float, float]:
    """Local bounding boxes; passive body envelopes need supplier sample review."""
    return {
        "hfbr": (-8.89, -2.03, 10.16, 18.8, 7.62),
        "dip8": (0.635, -1.095, 6.35, 9.81, 5.0),
        "sip3": (-3.26, -3.21, 11.6, 8.5, 10.4),
        "resistor": (0.58, -1.75, 9.0, 3.5, 3.5),
        "capacitor": (-1.23, -1.5, 5.0, 3.0, 5.0),
        "electrolytic": (-1.5, -2.5, 5.0, 5.0, 11.0),
        "diode": (-2.3, -1.5, 4.6, 3, 2.5),
        "led": (-0.23, -1.5, 3.0, 3.0, 5.0),
        "header3": (-1.27, -1.27, 2.54, 7.62, 8.5),
        "terminal2": (-1.27, -1.27, 2.54, 5.08, 1.0),
        "testpoint": (-0.75, -0.75, 1.5, 1.5, 0.1),
    }[kind]


def generate() -> None:
    design = json.loads((ROOT / "hardware/prototype/design.json").read_text())
    # Mechanical clearance refinements from shared envelope analysis.
    for part in design["parts"]:
        if part["ref"] == "C2":
            part["position_mm"] = [43, 15]
        if part["ref"] == "TP5":
            part["position_mm"] = [39, 20]
    (ROOT / "hardware/prototype/design.json").write_text(json.dumps(design, indent=2) + "\n")
    parts = design["parts"]
    nets = sorted({net for p in parts for net in p["pins"].values() if net})
    unused_names = {
        (p["ref"], n): f"unconnected-({p['ref']}-NC-Pad{n})"
        for p in parts
        for n, net in p["pins"].items()
        if net is None
    }
    nets += sorted(unused_names.values())
    net_id = {net: i + 1 for i, net in enumerate(nets)}
    symbols = []
    instances = []
    sheet_id = uid("sheet")

    def symbol(
        ref: str, pins: dict[str, str | None], value: str, index: int, power_flag: str | None = None
    ) -> None:
        name = "OMA_" + ref.replace("#", "FLAG")
        lib_id = "OMA:" + name
        left = []
        right = []
        for number, net in pins.items():
            output = (
                (ref == "U1" and number == "3")
                or (ref == "U2" and number in ("3", "5"))
                or (ref == "RX1" and number == "1")
            )
            (right if output else left).append((number, net))
        geometry = []
        positions = {}
        pin_types = {}
        for side, values in [("left", left), ("right", right)]:
            for i, (number, net) in enumerate(values):
                x = -15.24 if side == "left" else 15.24
                y = (len(values) - 1) * 1.27 - i * 2.54
                positions[number] = (x, y)
                typ = "passive"
                if ref == "U2":
                    typ = (
                        "power_in"
                        if number in ("4", "8")
                        else "open_collector"
                        if number in ("3", "5")
                        else "input"
                    )
                if ref == "U1":
                    typ = "power_out" if number == "3" else "power_in"
                if ref == "RX1":
                    typ = (
                        "open_collector"
                        if number == "1"
                        else "power_in"
                        if number in ("2", "3")
                        else "passive"
                    )
                if ref == "TX1" and number in ("3", "4", "5", "8"):
                    typ = "no_connect"
                if ref == "RX1" and number in ("5", "8"):
                    typ = "no_connect"
                if power_flag:
                    typ = "power_out"
                pin_types[number] = typ
                pin_name = net if net else "NC"
                geometry.append(
                    f'(pin {typ} line (at {x} {y} {0 if side == "left" else 180}) (length 5.08) (name "{pin_name}" (effects (font (size 1 1)))) (number "{number}" (effects (font (size 1 1)))))'
                )
        count = max(len(left), len(right))
        half = max(5.08, count * 1.27 + 1.27)
        symbols.append(f'''(symbol "{lib_id}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
          (property "Reference" "{ref}" (at 0 {half + 2.54} 0) (effects (font (size 1.27 1.27))))
          (property "Value" "{value}" (at 0 {-half - 2.54} 0) (effects (font (size 1.27 1.27))))
          (symbol "{name}_0_1" (rectangle (start -10.16 {half}) (end 10.16 {-half}) (stroke (width .254) (type default)) (fill (type background))))
          (symbol "{name}_1_1" {"".join(geometry)}))''')
        x = 40.64 + (index % 5) * 53.34
        y = 35.56 + (index // 5) * 35.56
        item_id = uid(ref)
        instances.append(f'''(symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit 1) (in_bom {"no" if power_flag else "yes"}) (on_board {"no" if power_flag else "yes"}) (dnp no) (uuid "{item_id}")
          (property "Reference" "{ref}" (at {x} {y - half - 2.54} 0) (effects (font (size 1.27 1.27))))
          (property "Value" "{value}" (at {x} {y + half + 2.54} 0) (effects (font (size 1.0 1.0))))
          (property "Footprint" "{"OMA:Mount_M3" if ref.startswith("H") else "OMA:" + ref if not power_flag else ""}" (at {x} {y} 0) (effects (font (size 1.0 1.0)) hide))
          (instances (project "oma_link_adapter" (path "/{sheet_id}" (reference "{ref}") (unit 1)))))''')
        for number, (dx, dy) in positions.items():
            px = round(x + dx, 4)
            py = round(y - dy, 4)
            net = pins[number]
            if net:
                ex = round(px + (-5.08 if dx < 0 else 5.08), 4)
                instances.append(
                    f'(wire (pts (xy {px} {py}) (xy {ex} {py})) (stroke (width 0) (type default)) (uuid "{uid(ref + number + "wire")}"))'
                )
                instances.append(
                    f'(label "{net}" (at {ex} {py} {0 if dx < 0 else 180}) (effects (font (size 1.0 1.0)) (justify {"left" if dx < 0 else "right"} bottom)) (uuid "{uid(ref + number + "label")}"))'
                )
            else:
                instances.append(f'(no_connect (at {px} {py}) (uuid "{uid(ref + number + "nc")}"))')

    for i, p in enumerate(parts):
        symbol(p["ref"], p["pins"], p["value"], i)
    for i in range(4):
        symbol(f"H{i + 1}", {}, "Mount_M3", len(parts) + i)
    for i, net in enumerate(["VIN_PROTECTED", "GND"]):
        symbol("#FLG" + str(i + 1), {"1": net}, "Bench power reference", len(parts) + 4 + i, net)
    schematic = f'''(kicad_sch (version 20250114) (generator "oma_engineering") (uuid "{sheet_id}") (paper "A3")
      (title_block (title "OMA Target A optical adapter — DESIGN REVIEW ONLY") (rev "A0") (company "Kadhiravan EG — All Rights Reserved"))
      (lib_symbols {"".join(symbols)}) {"".join(instances)}
      (text "NOT FOR FABRICATION. Optical operating window and component footprints require independent review." (at 40.64 231.14 0) (effects (font (size 1.27 1.27)) (justify left)))
      (sheet_instances (path "/" (page "1"))))'''
    sch_dir = ROOT / "hardware/prototype/schematics"
    (sch_dir / "oma_link_adapter.kicad_sch").write_text(schematic + "\n")
    (sch_dir / "OMA.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "oma_engineering") '
        + "".join(symbols)
        + ")\n"
    )
    (sch_dir / "sym-lib-table").write_text(
        '(sym_lib_table (version 7) (lib (name "OMA") (type "KiCad") (uri "${KIPRJMOD}/OMA.kicad_sym") (options "") (descr "Original OMA symbols")))\n'
    )
    (sch_dir / "oma_link_adapter.kicad_pro").write_text(
        json.dumps({"meta": {"filename": "oma_link_adapter.kicad_pro", "version": 1}}, indent=2)
        + "\n"
    )
    (sch_dir / "fp-lib-table").write_text(
        '(fp_lib_table (version 7) (lib (name "OMA") (type "KiCad") (uri "${KIPRJMOD}/../pcb/OMA.pretty") (options "") (descr "Original OMA review footprints")))\n'
    )
    footprints = []
    pads = []
    pcb_dir = ROOT / "hardware/prototype/pcb"
    lib = pcb_dir / "OMA.pretty"
    lib.mkdir(exist_ok=True)
    for p in parts:
        ref = p["ref"]
        kind = p["kind"]
        cx, cy = p["position_mm"]
        x, y, w, h, _ = body_box(kind)
        props = f'(property "Reference" "{ref}" (at 0 -3) (layer "F.Fab") (effects (font (size 1 1) (thickness .15)))) (property "Value" "{p["value"]}" (at 0 -4) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))'
        shapes = f'(fp_rect (start {x} {y}) (end {x + w} {y + h}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))'
        shapes += f'(fp_rect (start {x - 0.5} {y - 0.5}) (end {x + w + 0.5} {y + h + 0.5}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))'
        pad_lines = []
        for number, (dx, dy) in physical_pads(kind).items():
            net = p["pins"][number]
            size = 1.8 if kind == "hfbr" else 1.7
            drill = 1.01 if kind == "hfbr" else 0.9
            net_clause = (
                f'(net {net_id[net]} "/{net}")'
                if net
                else f'(net {net_id[unused_names[(ref, number)]]} "{unused_names[(ref, number)]}")'
            )
            if kind in ("testpoint", "diode"):
                sx, sy = (1.5, 1.5) if kind == "testpoint" else (2.0, 1.8)
                line = f'(pad "{number}" smd {"circle" if kind == "testpoint" else "rect"} (at {dx} {dy}) (size {sx} {sy}) (layers "F.Cu" "F.Paste" "F.Mask") {net_clause})'
                pads.append(
                    {
                        "ref": ref,
                        "number": number,
                        "x": cx + dx,
                        "y": cy + dy,
                        "net": net,
                        "radius": max(sx, sy) / 2,
                        "layers": [0],
                    }
                )
            else:
                line = f'(pad "{number}" thru_hole {"rect" if number == "1" else "circle"} (at {dx} {dy}) (size {size} {size}) (drill {drill}) (layers "*.Cu" "*.Mask") {net_clause})'
                pads.append(
                    {
                        "ref": ref,
                        "number": number,
                        "x": cx + dx,
                        "y": cy + dy,
                        "net": net,
                        "radius": size / 2 * (1.4143 if number == "1" else 1),
                        "layers": [0, 1],
                    }
                )
            pad_lines.append(line)
        local = f'(footprint "OMA:{ref}" (version 20241229) (generator "oma_engineering") (layer "F.Cu") {props} {shapes} {"".join(pad_lines)})'
        (lib / f"{ref}.kicad_mod").write_text(local + "\n")
        footprints.append(
            local.replace('(version 20241229) (generator "oma_engineering")', "").replace(
                '(layer "F.Cu")',
                f'(layer "F.Cu") (at {cx} {cy}) (path "/{sheet_id}/{uid(ref)}")',
                1,
            )
        )
    (lib / "Mount_M3.kicad_mod").write_text(
        '(footprint "OMA:Mount_M3" (version 20241229) (generator "oma_engineering") (layer "F.Cu") (property "Reference" "REF**" (at 0 -3) (layer "F.Fab") (effects (font (size 1 1) (thickness .15)))) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))\n'
    )
    edges = []
    for a, b in [((0, 0), (80, 0)), ((80, 0), (80, 50)), ((80, 50), (0, 50)), ((0, 50), (0, 0))]:
        edges.append(
            f'(gr_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width .05) (type default)) (layer "Edge.Cuts") (uuid "{uid(str(a))}"))'
        )
    for index, (x, y) in enumerate(design["board"]["mounting_holes_mm"]):
        footprints.append(
            f'(footprint "OMA:Mount_M3" (layer "F.Cu") (at {x} {y}) (path "/{sheet_id}/{uid(f"H{index + 1}")}") (property "Value" "Mount_M3" (at 0 -4) (layer "F.Fab") (effects (font (size 1 1) (thickness .15)))) (property "Reference" "H{index + 1}" (at 0 -3) (layer "F.Fab") (effects (font (size 1 1) (thickness .15)))) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))'
        )
        pads.append(
            {
                "ref": f"H{index + 1}",
                "number": "",
                "x": x,
                "y": y,
                "net": None,
                "radius": 1.6,
                "layers": [0, 1],
            }
        )
    pcb = f"""(kicad_pcb (version 20241229) (generator "oma_engineering") (general (thickness 1.6)) (paper "A4")
      (title_block (title "OMA optical adapter — DESIGN REVIEW ONLY") (rev "A0"))
      (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "b.silkscreen") (37 "F.SilkS" user "f.silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "b.courtyard") (47 "F.CrtYd" user "f.courtyard") (48 "B.Fab" user) (49 "F.Fab" user))
      (setup (pad_to_mask_clearance 0))
      {"".join(f'(net {i} "{name if name.startswith("unconnected-") else "/" + name}")' for name, i in net_id.items())}
      {"".join(footprints)} {"".join(edges)}
      (gr_text "OMA A0 — REVIEW ONLY" (at 42 3) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))
      (gr_text "TX" (at 48 34) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))
      (gr_text "RX" (at 69 34) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))
      )"""
    (pcb_dir / "oma_link_adapter.kicad_pcb").write_text(pcb + "\n")
    (pcb_dir / "oma_link_adapter.kicad_pro").write_text(
        json.dumps(
            {
                "meta": {"filename": "oma_link_adapter.kicad_pro", "version": 1},
                "board": {
                    "design_settings": {
                        "rules": {
                            "min_clearance": 0.25,
                            "min_track_width": 0.25,
                            "min_via_diameter": 0.8,
                            "min_through_hole_diameter": 0.3,
                            "min_hole_clearance": 0.25,
                            "min_copper_edge_clearance": 0.5,
                        }
                    }
                },
            },
            indent=2,
        )
        + "\n"
    )
    (pcb_dir / "fp-lib-table").write_text(
        '(fp_lib_table (version 7) (lib (name "OMA") (type "KiCad") (uri "${KIPRJMOD}/OMA.pretty") (options "") (descr "Original review-candidate footprints")))\n'
    )
    (pcb_dir / "routing-input.json").write_text(
        json.dumps(
            {
                "pads": pads,
                "nets": {
                    net: code for net, code in net_id.items() if not net.startswith("unconnected-")
                },
            },
            indent=2,
        )
        + "\n"
    )
    print(
        f"Generated {len(parts)} schematic symbols and PCB footprints; routing is a separate stage."
    )


if __name__ == "__main__":
    generate()
