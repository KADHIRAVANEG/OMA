"""Headless publication-friendly charts with explicit simulation captions."""

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

from oma.analysis import distance_sweep, reliability_sweep
from oma.config import Scenario
from oma.topology import make_topology

CAPTION = "Hypothetical analytical simulation; not measured hardware. See scenario assumptions."


def generate(scenarios: list[Scenario], results: list[dict[str, Any]], output: Path) -> None:
    """Write six plot types; absent/outage metrics remain missing, not zero."""
    output.mkdir(parents=True, exist_ok=True)
    rows = [
        {"label": f"{result['scenario']}\n{link['id']}", **link}
        for result in results
        for link in result["links"]
    ]
    frame = pd.DataFrame(rows)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

    def save(name: str, title: str, ylabel: str) -> None:
        plt.title(title)
        plt.ylabel(ylabel)
        plt.figtext(0.5, 0.01, CAPTION, ha="center", fontsize=8)
        plt.tight_layout(rect=(0, 0.06, 1, 1))
        plt.savefig(output / f"{name}.png", dpi=160)
        plt.close()

    plt.figure(figsize=(12, 5))
    x = range(len(frame))
    plt.bar(x, frame["raw_bandwidth_bps"] / 1e9, label="Raw", color="#607d8b")
    plt.bar(x, frame["useful_throughput_bps"] / 1e9, label="Useful", color="#28a8a8")
    plt.xticks(list(x), frame["label"].tolist(), rotation=35, ha="right", fontsize=7)
    plt.legend()
    save("bandwidth", "Raw bandwidth and delivered payload (configured operating points)", "Gb/s")

    plt.figure(figsize=(12, 5))
    plt.bar(frame["label"], frame["energy_per_useful_bit_j"] * 1e12, color="#398a98")
    plt.xticks(rotation=35, ha="right", fontsize=7)
    save("energy", "Energy per delivered useful bit (includes idle and laser power)", "pJ/bit")

    plt.figure(figsize=(9, 5))
    for scenario in scenarios:
        for key, link in scenario.links.items():
            sweep = pd.DataFrame(distance_sweep(link))
            plt.plot(sweep["distance_m"], sweep["latency_s"] * 1e9, label=f"{scenario.name}/{key}")
    plt.xlabel("Link distance (m)")
    plt.legend(fontsize=6)
    save("latency-distance", "Expected successful packet latency; includes serialization", "ns")

    optical = frame[frame["link_type"] == "optical"]
    plt.figure(figsize=(12, 5))
    bottom = [0.0] * len(optical)
    for parameter, label in [
        ("coupling_loss_db", "Coupling"),
        ("fixed_loss_db", "Fixed"),
        ("length_m", "Propagation"),
    ]:
        values = [
            row["parameters"][parameter]
            * (row["parameters"]["attenuation_db_per_m"] if parameter == "length_m" else 1)
            for _, row in optical.iterrows()
        ]
        plt.bar(optical["label"], values, bottom=bottom, label=label)
        bottom = [a + b for a, b in zip(bottom, values, strict=True)]
    plt.scatter(
        optical["label"],
        [row["parameters"]["loss_budget_db"] for _, row in optical.iterrows()],
        marker="_",
        s=180,
        color="black",
        label="Configured budget",
    )
    plt.xticks(rotation=35, ha="right", fontsize=7)
    plt.legend()
    save("optical-loss", "Optical loss budget (no inferred receiver sensitivity)", "dB")

    scenario = next((s for s in scenarios if s.topology["endpoints"] > 2), scenarios[0])
    graph = make_topology(scenario.topology["kind"], scenario.topology["endpoints"])
    plt.figure(figsize=(8, 5))
    nx.draw_networkx(
        graph,
        pos=nx.spring_layout(graph, seed=42),
        node_color="#9edbdb",
        node_size=1200,
        edge_color="#517a8a",
    )
    save("topology", f"Logical {scenario.topology['kind']} graph: {scenario.name}", "")

    plt.figure(figsize=(9, 5))
    for scenario in scenarios:
        for key, link in scenario.links.items():
            sweep = pd.DataFrame(reliability_sweep(link))
            plt.semilogx(
                sweep["ber"], sweep["useful_throughput_bps"] / 1e9, label=f"{scenario.name}/{key}"
            )
    plt.xlabel("Independent bit error probability (configured packet length and retry overhead)")
    plt.legend(fontsize=6)
    save("sensitivity", "Reliability sensitivity of delivered throughput", "Gb/s")
