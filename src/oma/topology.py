"""Graph routing and fluid offered-load analysis; not a packet queue simulator."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import networkx as nx


@dataclass(frozen=True)
class Flow:
    source: str
    target: str
    demand_bps: float

    def __post_init__(self) -> None:
        if (
            isinstance(self.demand_bps, bool)
            or not isinstance(self.demand_bps, (int, float))
            or not math.isfinite(self.demand_bps)
            or self.demand_bps < 0
        ):
            raise ValueError("flow demand must be a finite nonnegative number (not boolean)")


def make_topology(kind: str, endpoints: int) -> nx.Graph[str]:
    """Use a hub for star/shared fabric and a complete graph for mesh.

    Shared fabric additionally has one global medium capacity. Edge capacity is
    conservatively shared by both directions. Ring of two nodes is one edge.
    """
    if isinstance(endpoints, bool) or not isinstance(endpoints, int) or endpoints < 2:
        raise ValueError("endpoints must be an integer >= 2")
    nodes = [f"n{i}" for i in range(endpoints)]
    graph: nx.Graph[str] = nx.Graph()
    graph.add_nodes_from(nodes)
    if kind == "point_to_point":
        if endpoints != 2:
            raise ValueError("point_to_point requires two endpoints")
        graph.add_edge(*nodes)
    elif kind in {"star", "shared"}:
        graph.add_edges_from(("hub", node) for node in nodes)
    elif kind == "ring":
        graph.add_edges_from((nodes[i], nodes[(i + 1) % endpoints]) for i in range(endpoints))
    elif kind == "mesh":
        graph = nx.complete_graph(nodes)
    else:
        raise ValueError(f"unknown topology: {kind}")
    graph.graph["kind"] = kind
    return graph


def analyze(
    graph: nx.Graph[str],
    flows: list[Flow],
    capacity_bps: float,
    hop_latency_s: float | None,
    switching_latency_s: float,
    failed_edges: list[list[str]],
) -> dict[str, object]:
    """Shortest-hop paths and conservative uniform scaling under contention.

    All routable flows scale by the worst resource overload. This is feasible but
    not max-min fair. Unroutable flows get zero. No queueing latency is inferred.
    Failed edges are removed before routing; capacity is per undirected edge.
    Unavailable hop latency is reported as null without removing logical paths.
    """
    required = [capacity_bps, switching_latency_s]
    if hop_latency_s is not None:
        required.append(hop_latency_s)
    if not all(math.isfinite(x) and x >= 0 for x in required):
        raise ValueError("capacity and latencies must be finite and nonnegative")
    work = graph.copy()
    for edge in failed_edges:
        if len(edge) != 2 or not graph.has_edge(*edge):
            raise ValueError(f"unknown failed edge: {edge}")
        work.remove_edge(edge[0], edge[1])
    loads: dict[tuple[str, str], float] = {}
    routes: list[dict[str, Any]] = []
    offered = 0.0
    for flow in flows:
        if flow.source not in graph or flow.target not in graph or flow.source == flow.target:
            raise ValueError("flows require distinct, known endpoints")
        try:
            path = nx.shortest_path(work, flow.source, flow.target)
        except nx.NetworkXNoPath:
            path = []
        if path:
            offered += flow.demand_bps
        for a, b in zip(path, path[1:], strict=False):
            key = (min(a, b), max(a, b))
            loads[key] = loads.get(key, 0.0) + flow.demand_bps
        routes.append(
            {
                "source": flow.source,
                "target": flow.target,
                "path": path,
                "demand_bps": flow.demand_bps,
                "uncongested_latency_s": (len(path) - 1) * hop_latency_s
                + max(0, len(path) - 2) * switching_latency_s
                if path and hop_latency_s is not None
                else None,
            }
        )
    peak = max(loads.values(), default=0.0)
    if graph.graph["kind"] == "shared":
        peak = max(peak, offered)
    scale = min(1.0, capacity_bps / peak) if peak else 1.0
    for route in routes:
        route["delivered_bps"] = float(route["demand_bps"]) * scale if route["path"] else 0.0
    return {
        "routes": routes,
        "offered_load_scale": scale,
        "edge_offered_utilization": {
            f"{a}--{b}": load / capacity_bps if capacity_bps else None
            for (a, b), load in loads.items()
        },
        "shared_offered_utilization": offered / capacity_bps
        if graph.graph["kind"] == "shared" and capacity_bps
        else None,
        "edges": work.number_of_edges(),
        "nodes": work.number_of_nodes(),
        "disconnected_flows": sum(not route["path"] for route in routes),
    }
