import { opticalLinks } from "../data/opticalLinks";
import type { SimulationLink, SimulationResult } from "../types";
const record = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);
const nonnegative = (value: unknown): value is number =>
  typeof value === "number" && Number.isFinite(value) && value >= 0;
const nullable = (value: unknown): value is number | null =>
  value === null || nonnegative(value);
function isLink(value: unknown): value is SimulationLink {
  if (!record(value)) return false;
  return (
    ["id", "source", "destination"].every(
      (key) => typeof value[key] === "string" && value[key].length > 0,
    ) &&
    value.source !== value.destination &&
    (value.link_type === "electrical" || value.link_type === "optical") &&
    value.validation_status === "simulated_unvalidated" &&
    [
      "distance_m",
      "raw_bandwidth_bps",
      "useful_throughput_bps",
      "total_power_w",
      "loss_db",
    ].every((key) => nonnegative(value[key])) &&
    nullable(value.latency_s) &&
    nullable(value.energy_per_useful_bit_j) &&
    Number(value.useful_throughput_bps) <= Number(value.raw_bandwidth_bps)
  );
}
export function parseSimulation(value: unknown): SimulationResult {
  if (
    !record(value) ||
    value.schema_version !== 1 ||
    typeof value.scenario !== "string" ||
    !value.scenario ||
    !Array.isArray(value.links) ||
    value.links.length === 0 ||
    !value.links.every(isLink)
  ) {
    throw new Error(
      "Invalid simulation JSON. Expected OMA schema 1 with SI metrics and simulated_unvalidated status.",
    );
  }
  if (new Set(value.links.map((l) => l.id)).size !== value.links.length)
    throw new Error("Duplicate simulation link IDs");
  return { schema_version: 1, scenario: value.scenario, links: value.links };
}
export function matchingSimulation(
  result: SimulationResult | null,
  id: string,
  mode: "oma" | "conventional",
): SimulationLink | undefined {
  const route = opticalLinks.find((link) => link.id === id);
  return result?.links.find(
    (link) =>
      link.id === id &&
      link.source === route?.source &&
      link.destination === route.destination &&
      link.link_type === (mode === "oma" ? "optical" : "electrical"),
  );
}
