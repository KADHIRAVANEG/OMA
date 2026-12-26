"""Reproducible exports, distance sweeps and conditional break-even comparisons."""

from dataclasses import asdict, replace
from typing import Any

import numpy as np

from oma.config import Scenario
from oma.models import Link, evaluate
from oma.topology import Flow, analyze, make_topology


def run(scenario: Scenario) -> dict[str, Any]:
    """Schema 1 is also the visualization import contract; no measured values."""
    links = []
    for key, link in scenario.links.items():
        source, destination = scenario.endpoints[key]
        links.append(
            {
                "id": key,
                "source": source,
                "destination": destination,
                "link_type": link.kind,
                "distance_m": link.length_m,
                "validation_status": "simulated_unvalidated",
                "parameters": asdict(link),
                **asdict(evaluate(link)),
            }
        )
    top = scenario.topology
    template = scenario.links[top["link_id"]]
    metric = evaluate(template)
    topology = analyze(
        make_topology(top["kind"], top["endpoints"]),
        [Flow(**flow) for flow in top["flows"]],
        metric.useful_throughput_bps,
        evaluate(replace(template, switching_latency_s=0)).latency_s,
        template.switching_latency_s,
        top["failed_edges"],
    )
    return {
        "schema_version": 1,
        "scenario": scenario.name,
        "provenance": scenario.provenance,
        "links": links,
        "topology": topology,
    }


def distance_sweep(link: Link) -> list[dict[str, Any]]:
    """0–1 m at 101 fixed samples; all other assumptions held fixed."""
    return [
        {"distance_m": float(distance), **asdict(evaluate(replace(link, length_m=float(distance))))}
        for distance in np.linspace(0, 1, 101)
    ]


def break_even(electrical: Link, optical: Link) -> dict[str, Any]:
    """First sampled distance with optical energy advantage at no less throughput.

    Normalize raw bandwidth and traffic/reliability assumptions to the electrical
    baseline. Report grid resolution and all retained physical assumptions.
    This is not an interpolated crossing or a universal technology threshold.
    """
    normalized_raw = electrical.rate_bps * electrical.channels
    optical = replace(
        optical,
        rate_bps=normalized_raw / optical.channels,
        utilization=electrical.utilization,
        protocol_efficiency=electrical.protocol_efficiency,
        ber=electrical.ber,
        availability=electrical.availability,
        packet_bits=electrical.packet_bits,
        retry_overhead_s=electrical.retry_overhead_s,
    )
    candidates = []
    for distance in np.linspace(0, 1, 101):
        e = evaluate(replace(electrical, length_m=float(distance)))
        o = evaluate(replace(optical, length_m=float(distance)), normalized_raw_bps=normalized_raw)
        if (
            e.energy_per_useful_bit_j is not None
            and o.energy_per_useful_bit_j is not None
            and o.energy_per_useful_bit_j < e.energy_per_useful_bit_j
            and o.useful_throughput_bps >= e.useful_throughput_bps
        ):
            candidates.append(float(distance))
    return {
        "first_qualifying_distance_m": min(candidates) if candidates else None,
        "grid_step_m": 0.01,
        "range_m": [0, 1],
        "criterion": "lower energy/useful bit with at least electrical useful throughput",
        "normalized_raw_bandwidth_bps": normalized_raw,
        "electrical_parameters": asdict(electrical),
        "optical_parameters": asdict(optical),
        "status": "conditional analytical estimate; not a hardware prediction",
    }


def reliability_sweep(link: Link) -> list[dict[str, Any]]:
    """Sweep independent BER from 1e-15 to 1e-3; retain configured availability."""
    return [
        {"ber": float(ber), **asdict(evaluate(replace(link, ber=float(ber))))}
        for ber in np.logspace(-15, -3, 25)
    ]
