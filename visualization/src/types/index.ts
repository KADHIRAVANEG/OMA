export type Vec3 = [number, number, number];
export type LayerId =
  | "components"
  | "signals"
  | "optical"
  | "optical2"
  | "power"
  | "ground"
  | "bottom";
export type ComponentKind =
  | "cpu"
  | "gpu"
  | "memory"
  | "controller"
  | "storage"
  | "eoi"
  | "power"
  | "connector";
export interface BoardComponent {
  id: string;
  name: string;
  shortName: string;
  kind: ComponentKind;
  position: Vec3;
  size: Vec3;
  role: string;
  interfaces: string[];
  direction: string;
  assumptions: string;
  limitations: string;
  subsystem: string;
}
export interface OpticalLink {
  id: string;
  name: string;
  source: string;
  destination: string;
  layer: "optical" | "optical2";
  points: Vec3[];
  flowModes: FlowMode[];
}
export type FlowMode =
  "cpu-gpu" | "cpu-memory" | "cpu-storage" | "gpu-memory" | "multi";
export type CameraPreset =
  "isometric" | "top" | "side" | "reset" | "saved" | "fit";
export interface BoardConfig {
  widthMm: number;
  depthMm: number;
  bendRadiusMm: number;
  clearanceMm: number;
}
export interface SimulationLink {
  id: string;
  source: string;
  destination: string;
  link_type: "electrical" | "optical";
  distance_m: number;
  raw_bandwidth_bps: number;
  useful_throughput_bps: number;
  latency_s: number | null;
  total_power_w: number;
  energy_per_useful_bit_j: number | null;
  loss_db: number;
  validation_status: "simulated_unvalidated";
}
export interface SimulationResult {
  schema_version: 1;
  scenario: string;
  links: SimulationLink[];
}
