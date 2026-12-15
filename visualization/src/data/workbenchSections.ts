export const workbenchSections = [
  {
    id: "overview",
    label: "Overview",
    description: "Explore the proposed optical-first architecture.",
  },
  {
    id: "blueprint",
    label: "Blueprint",
    description: "Inspect the original 2D mechanical drawing in blue.",
  },
  {
    id: "components",
    label: "Components",
    description: "Inspect component roles and interfaces.",
  },
  {
    id: "layers",
    label: "Layers",
    description: "Explore and separate the hybrid board stack.",
  },
  {
    id: "flow",
    label: "Data flow",
    description: "Follow logical communication along optical routes.",
  },
  {
    id: "simulation",
    label: "Simulation",
    description: "Load and inspect analytical model results.",
  },
  {
    id: "settings",
    label: "Settings",
    description: "Adjust illustrative geometry and rendering.",
  },
] as const;
export type WorkbenchSection = (typeof workbenchSections)[number]["id"];
