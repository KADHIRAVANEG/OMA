import { describe, expect, it } from "vitest";
import { components } from "../src/data/components";
import { opticalLinks } from "../src/data/opticalLinks";
import { defaultBoard, layerHeight, layers } from "../src/data/architecture";
import { roundedRoute, pulsePosition } from "../src/lib/routing";
import { parseSimulation, matchingSimulation } from "../src/lib/simulation";
import { useArchitecture } from "../src/hooks/useArchitecture";

const valid = {
  schema_version: 1,
  scenario: "test",
  links: [
    {
      id: "cpu-gpu",
      source: "cpu",
      destination: "gpu",
      link_type: "optical",
      distance_m: 0.15,
      raw_bandwidth_bps: 25e9,
      useful_throughput_bps: 10e9,
      latency_s: 1e-8,
      total_power_w: 1,
      energy_per_useful_bit_j: 1e-10,
      loss_db: 3,
      validation_status: "simulated_unvalidated",
    },
  ],
};
describe("architecture invariants", () => {
  it("keeps components inside the illustrative board envelope", () => {
    for (const c of components) {
      expect(Math.abs(c.position[0]) + c.size[0] / 2).toBeLessThan(
        defaultBoard.widthMm / 2,
      );
      expect(Math.abs(c.position[2]) + c.size[2] / 2).toBeLessThan(
        defaultBoard.depthMm / 2,
      );
    }
    expect(new Set(components.map((c) => c.id)).size).toBe(components.length);
  });
  it("routes between known endpoints with distinct layer elevations", () => {
    for (const link of opticalLinks) {
      expect(components.some((c) => c.id === link.source)).toBe(true);
      expect(components.some((c) => c.id === link.destination)).toBe(true);
    }
    expect(new Set(layers.map((l) => layerHeight(l.id, 1))).size).toBe(7);
    expect(
      layerHeight("components", 1) - layerHeight("bottom", 1),
    ).toBeGreaterThan(75);
  });
  it("preserves exact route endpoints and keeps pulses on the same geometry", () => {
    for (const link of opticalLinks) {
      const curve = roundedRoute(link.points, 7);
      expect(curve.getPointAt(0).toArray()).toEqual(link.points[0]);
      expect(
        curve.getPointAt(1).distanceTo(curve.getPointAt(0.999999)),
      ).toBeLessThan(0.001);
      for (const t of [0, 0.25, 0.5, 0.75])
        expect(
          pulsePosition(curve, t).distanceTo(curve.getPointAt(t)),
        ).toBeLessThan(1e-10);
    }
  });
  it("matches independent straight-line distance and direction", () => {
    const curve = roundedRoute(
      [
        [0, 0, 0],
        [30, 0, 40],
      ],
      7,
    );
    expect(curve.getLength()).toBeCloseTo(50);
    expect(pulsePosition(curve, 0.5).toArray()).toEqual([15, 0, 20]);
    expect(pulsePosition(curve, 0.25, true).toArray()).toEqual([22.5, 0, 30]);
  });
  it("rejects invalid route geometry", () => {
    expect(() => roundedRoute([[0, 0, 0]], 1)).toThrow();
    expect(() =>
      roundedRoute(
        [
          [0, 0, 0],
          [1, 0, 0],
        ],
        0,
      ),
    ).toThrow();
    expect(() =>
      roundedRoute(
        [
          [0, 0, 0],
          [0, 0, 0],
        ],
        1,
      ),
    ).toThrow();
  });
  it("toggles layers, keeps animation paused initially and saves presets", () => {
    const s = useArchitecture.getState();
    expect(s.playing).toBe(false);
    s.toggleLayer("optical");
    expect(useArchitecture.getState().visible.optical).toBe(false);
    s.toggleLayer("optical");
    s.setCamera("top");
    expect(useArchitecture.getState().cameraPreset).toBe("top");
  });
});
describe("simulation contract", () => {
  it("accepts schema 1 and prevents comparing mismatched technologies", () => {
    const parsed = parseSimulation(valid);
    expect(parsed.links[0]?.raw_bandwidth_bps).toBe(25e9);
    expect(matchingSimulation(parsed, "cpu-gpu", "oma")).toBeDefined();
    expect(
      matchingSimulation(parsed, "cpu-gpu", "conventional"),
    ).toBeUndefined();
  });
  it("accepts unavailable energy and latency on failed links", () => {
    const value = structuredClone(valid);
    Object.assign(value.links[0]!, {
      latency_s: null,
      energy_per_useful_bit_j: null,
      useful_throughput_bps: 0,
    });
    expect(parseSimulation(value).links[0]?.latency_s).toBeNull();
  });
  it.each([
    {},
    null,
    { ...valid, schema_version: 2 },
    { ...valid, links: [] },
    { ...valid, links: [{ ...valid.links[0], total_power_w: -1 }] },
    { ...valid, links: [{ ...valid.links[0], latency_s: "1 ns" }] },
    { ...valid, links: [{ ...valid.links[0], validation_status: "measured" }] },
    { ...valid, links: [...valid.links, ...valid.links] },
  ])("rejects invalid/unsubstantiated output %j", (value) => {
    expect(() => parseSimulation(value)).toThrow();
  });
});

it("does not attach metrics to a route with mismatched endpoints", () => {
  const result = parseSimulation({
    ...valid,
    links: [{ ...valid.links[0], source: "storage", destination: "memory" }],
  });
  expect(matchingSimulation(result, "cpu-gpu", "oma")).toBeUndefined();
});
