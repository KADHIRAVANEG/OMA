import { create } from "zustand";
import { defaultBoard, layers } from "../data/architecture";
import type {
  BoardConfig,
  CameraPreset,
  FlowMode,
  LayerId,
  SimulationResult,
  Vec3,
} from "../types";

interface State {
  selected: string | null;
  selectionRevision: number;
  select: (id: string | null) => void;
  visible: Record<LayerId, boolean>;
  toggleLayer: (id: LayerId) => void;
  labels: boolean;
  playing: boolean;
  speed: number;
  reducedMotion: boolean;
  explosion: number;
  mode: "oma" | "conventional";
  flow: FlowMode;
  wavelength: string;
  quality: "adaptive" | "low" | "high";
  board: BoardConfig;
  cameraPreset: CameraPreset;
  cameraRevision: number;
  savedCamera: { position: Vec3; target: Vec3 } | null;
  simulation: SimulationResult | null;
  activeLinks: string[];
  set: (
    value: Partial<Omit<State, "set" | "select" | "toggleLayer" | "setCamera">>,
  ) => void;
  setCamera: (preset: CameraPreset) => void;
}
const visibility = Object.fromEntries(
  layers.map((l) => [l.id, true]),
) as Record<LayerId, boolean>;
export const useArchitecture = create<State>((set) => ({
  selected: null,
  selectionRevision: 0,
  select: (selected) =>
    set((state) => ({
      selected,
      selectionRevision: state.selectionRevision + 1,
    })),
  visible: visibility,
  toggleLayer: (id) =>
    set((s) => ({ visible: { ...s.visible, [id]: !s.visible[id] } })),
  labels: true,
  playing: false,
  speed: 1,
  reducedMotion:
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  explosion: 0,
  mode: "oma",
  flow: "cpu-gpu",
  wavelength: "#55d6e0",
  quality: "adaptive",
  board: defaultBoard,
  cameraPreset: "isometric",
  cameraRevision: 0,
  savedCamera: null,
  simulation: null,
  activeLinks: ["cpu-gpu", "cpu-memory", "cpu-storage", "gpu-memory"],
  set,
  setCamera: (preset) =>
    set((s) => ({
      cameraPreset: preset,
      cameraRevision: s.cameraRevision + 1,
    })),
}));
