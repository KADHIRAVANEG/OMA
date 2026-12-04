import type { OpticalLink } from "../types";
// Coordinates in millimeters; all routing is illustrative and deliberately exposed for review.
export const opticalLinks: OpticalLink[] = [
  {
    id: "cpu-gpu",
    name: "Processor → accelerator",
    source: "cpu",
    destination: "gpu",
    layer: "optical",
    points: [
      [5, 0, -46],
      [20, 0, -46],
      [20, 0, 13],
      [5, 0, 13],
    ],
    flowModes: ["cpu-gpu", "multi"],
  },
  {
    id: "cpu-memory",
    name: "Processor → memory bridge",
    source: "cpu",
    destination: "memory",
    layer: "optical2",
    points: [
      [5, 0, -46],
      [5, 0, -15],
      [44, 0, -15],
      [44, 0, -30],
    ],
    flowModes: ["cpu-memory", "multi"],
  },
  {
    id: "cpu-storage",
    name: "Processor → storage",
    source: "cpu",
    destination: "storage",
    layer: "optical2",
    points: [
      [5, 0, -46],
      [-5, 0, -46],
      [-5, 0, -15],
      [29, 0, -15],
      [29, 0, 80],
      [38, 0, 80],
    ],
    flowModes: ["cpu-storage", "multi"],
  },
  {
    id: "gpu-memory",
    name: "Accelerator → memory bridge",
    source: "gpu",
    destination: "memory",
    layer: "optical",
    points: [
      [5, 0, 13],
      [5, 0, 30],
      [37, 0, 30],
      [37, 0, -30],
      [44, 0, -30],
    ],
    flowModes: ["gpu-memory", "multi"],
  },
];
