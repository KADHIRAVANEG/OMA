# ruff: noqa: E501
# KiCad/SVG serialization records retain readable one-record-per-line formatting.
"""Conservative two-layer grid router for the review candidate; KiCad DRC is authoritative."""

from __future__ import annotations

import heapq
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRID = 0.25


def route() -> None:
    directory = ROOT / "hardware/prototype/pcb"
    data = json.loads((directory / "routing-input.json").read_text())
    pads = data["pads"]
    width = 321
    height = 201
    traces: dict[tuple[int, int, int], str] = {}
    segments = []
    vias = []
    failures = []

    def grid(x: float, y: float, layer: int) -> tuple[int, int, int]:
        return (round(x / GRID), round(y / GRID), layer)

    def blocked(node: tuple[int, int, int], net: str, via: bool = False) -> bool:
        x, y, layer = node
        if x < 4 or x > width - 5 or y < 4 or y > height - 5:
            return True
        for p in pads:
            if layer not in p["layers"] or p["net"] == net:
                continue
            margin = 0.7 if via else 0.45
            if math.hypot(x * GRID - p["x"], y * GRID - p["y"]) < p["radius"] + margin:
                return True
        radius = 4 if via else 3
        required = 0.81 if via else 0.56
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if math.hypot(dx, dy) * GRID >= required:
                    continue
                other = traces.get((x + dx, y + dy, layer))
                if other and other != net:
                    return True
        return False

    def search(
        starts: set[tuple[int, int, int]], goal: tuple[int, int, int], net: str
    ) -> list[tuple[int, int, int]]:
        def heuristic(n: tuple[int, int, int]) -> float:
            return abs(n[0] - goal[0]) + abs(n[1] - goal[1])

        queue = []
        cost = {}
        parent = {}
        for start in starts:
            heapq.heappush(queue, (heuristic(start), 0, start))
            cost[start] = 0
        while queue:
            _, distance, current = heapq.heappop(queue)
            if distance != cost.get(current):
                continue
            if current[:2] == goal[:2] and current[2] in goal_layers:
                path = [current]
                while current in parent:
                    current = parent[current]
                    path.append(current)
                return path[::-1]
            x, y, layer = current
            neighbors = [
                (x + 1, y, layer),
                (x - 1, y, layer),
                (x, y + 1, layer),
                (x, y - 1, layer),
                (x, y, 1 - layer),
            ]
            for neighbor in neighbors:
                via = neighbor[2] != layer
                if blocked(neighbor, net, via) or (via and blocked(current, net, True)):
                    continue
                extra = 14 if via else 1
                # Prefer horizontal front / vertical back, but allow legal detours.
                extra += 0 if via or (neighbor[0] != x) == (layer == 0) else 0.2
                updated = distance + extra
                if updated < cost.get(neighbor, math.inf):
                    cost[neighbor] = updated
                    parent[neighbor] = current
                    heapq.heappush(queue, (updated + heuristic(neighbor), updated, neighbor))
        return []

    ordered = sorted(data["nets"], key=lambda name: -sum(p["net"] == name for p in pads))
    for net in ordered:
        members = [p for p in pads if p["net"] == net]
        tree = {grid(members[0]["x"], members[0]["y"], layer) for layer in members[0]["layers"]}
        for p in members[1:]:
            goal_layers = p["layers"]
            goal = grid(p["x"], p["y"], goal_layers[0])
            path = search(tree, goal, net)
            if not path:
                failures.append(f"{net}:{p['ref']}.{p['number']}")
                continue
            for a, b in zip(path, path[1:], strict=False):
                if a[2] != b[2]:
                    pads.append(
                        {
                            "ref": "via",
                            "number": "",
                            "x": a[0] * GRID,
                            "y": a[1] * GRID,
                            "net": net,
                            "radius": 0.4,
                            "layers": [0, 1],
                        }
                    )
                    vias.append(
                        f'(via (at {a[0] * GRID} {a[1] * GRID}) (size .8) (drill .4) (layers "F.Cu" "B.Cu") (net {data["nets"][net]}))'
                    )
                else:
                    layer = "F.Cu" if a[2] == 0 else "B.Cu"
                    segments.append(
                        f'(segment (start {a[0] * GRID} {a[1] * GRID}) (end {b[0] * GRID} {b[1] * GRID}) (width .3) (layer "{layer}") (net {data["nets"][net]}))'
                    )
                traces[a] = net
                traces[b] = net
            tree.update(path)
        # Join off-grid physical pad centers to their nearest route node.
        for p in members:
            layer = p["layers"][0]
            node = grid(p["x"], p["y"], layer)
            if node not in tree:
                continue
            if math.hypot(node[0] * GRID - p["x"], node[1] * GRID - p["y"]) > 0.00001:
                segments.append(
                    f'(segment (start {p["x"]} {p["y"]}) (end {node[0] * GRID} {node[1] * GRID}) (width .3) (layer "{"F.Cu" if layer == 0 else "B.Cu"}") (net {data["nets"][net]}))'
                )
    for layer, net in [("F.Cu", "+5V"), ("B.Cu", "GND")]:
        connection = "yes" if layer == "F.Cu" else ""
        segments.append(
            f'(zone (net {data["nets"][net]}) (net_name "/{net}") (layer "{layer}") (hatch edge .5) (connect_pads {connection} (clearance .3)) (min_thickness .25) (fill yes (thermal_gap .3) (thermal_bridge_width .3)) (polygon (pts (xy 1 1) (xy 79 1) (xy 79 49) (xy 1 49))))'
        )
    pcb = (directory / "oma_link_adapter.kicad_pcb").read_text().rstrip()
    (directory / "oma_link_adapter.kicad_pcb").write_text(
        pcb[:-1] + "\n" + "\n".join(segments + vias) + "\n)\n"
    )
    report = {
        "status": "Designed",
        "segments": len(segments),
        "vias": len(vias),
        "unrouted": failures,
        "clearance_mm": 0.25,
        "note": "Grid routing is not a replacement for KiCad DRC or independent SI/manufacturing review.",
    }
    (ROOT / "docs/verification/routing.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    route()
