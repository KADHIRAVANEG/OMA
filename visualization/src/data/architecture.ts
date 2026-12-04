import type { BoardConfig, LayerId } from "../types";
export const defaultBoard: BoardConfig = {
  widthMm: 244,
  depthMm: 305,
  bendRadiusMm: 7,
  clearanceMm: 1.5,
};
export const colors = {
  background: "#14191e",
  pcb: "#174a41",
  optical: "#55d6e0",
  power: "#dba55c",
  control: "#89949d",
  metal: "#9ea8ab",
};
export const layers: {
  id: LayerId;
  name: string;
  description: string;
  color: string;
  y: number;
  order: number;
}[] = [
  {
    id: "components",
    name: "Components",
    description: "Packages, EOI and cooling",
    color: "#a8b4b8",
    y: 1.4,
    order: 3,
  },
  {
    id: "signals",
    name: "Electrical signals",
    description: "Control and comparison routes",
    color: colors.control,
    y: 0.9,
    order: 2,
  },
  {
    id: "optical",
    name: "Optical fabric · L1",
    description: "CPU / accelerator transport",
    color: colors.optical,
    y: 0.4,
    order: 1,
  },
  {
    id: "optical2",
    name: "Optical fabric · L2",
    description: "Memory / storage transport",
    color: "#94b6e5",
    y: -0.1,
    order: 0,
  },
  {
    id: "power",
    name: "Power distribution",
    description: "Electrical supply pathways",
    color: colors.power,
    y: -0.6,
    order: -1,
  },
  {
    id: "ground",
    name: "Ground reference",
    description: "Conceptual reference plane",
    color: "#747d80",
    y: -1.1,
    order: -2,
  },
  {
    id: "bottom",
    name: "Bottom substrate",
    description: "Board support and mountings",
    color: "#286354",
    y: -1.6,
    order: -3,
  },
];
export function layerHeight(id: LayerId, explosion: number): number {
  const layer = layers.find((l) => l.id === id);
  return layer ? layer.y + layer.order * explosion * 13 : 0;
}
export const designStatus = "Conceptual · hardware unvalidated";
