import { useCallback, useRef, useState } from "react";
import { MotherboardScene } from "./components/MotherboardScene";
import { PCBLayerExplorer } from "./components/PCBLayerExplorer";
import { ComponentInspector } from "./components/ComponentInspector";
import { useArchitecture } from "./hooks/useArchitecture";
import { components } from "./data/components";
import { opticalLinks } from "./data/opticalLinks";
import { parseSimulation } from "./lib/simulation";
import { exportConfiguration } from "./lib/exports";
import type { BoardConfig, CameraPreset, FlowMode } from "./types";

function Icon({
  name,
}: {
  name:
    | "reset"
    | "expand"
    | "download"
    | "cube"
    | "layers"
    | "play"
    | "pause"
    | "top"
    | "side";
}) {
  const paths = {
    reset: "M3 10a9 9 0 1 1 2 9 M3 3v7h7",
    expand: "M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5",
    download: "M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4",
    cube: "m12 2 9 5v10l-9 5-9-5V7l9-5Zm0 10v10M3 7l9 5 9-5",
    layers: "m12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    play: "m8 4 12 8-12 8V4Z",
    pause: "M8 4v16M16 4v16",
    top: "M4 4h16v16H4V4Zm8 0v16M4 12h16",
    side: "M3 12h18v7H3v-7Zm3 0V7h12v5",
  };
  return (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  );
}
const flowOptions: { value: FlowMode; label: string }[] = [
  { value: "cpu-gpu", label: "CPU → Accelerator" },
  { value: "cpu-memory", label: "CPU → Memory bridge" },
  { value: "cpu-storage", label: "CPU → Storage" },
  { value: "gpu-memory", label: "Accelerator → Memory" },
  { value: "multi", label: "Multi-endpoint communication" },
];
export default function App() {
  const s = useArchitecture();
  const [status, setStatus] = useState(
    "Ready. Select a component to inspect its role.",
  );
  const [tab, setTab] = useState<"layers" | "components">("layers");
  const [exportOpen, setExportOpen] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const root = useRef<HTMLDivElement>(null);
  const onStatus = useCallback((message: string) => setStatus(message), []);
  const exportScene = (kind: string) => {
    setExportOpen(false);
    if (!root.current?.querySelector("canvas")) {
      setStatus(
        "3D exports are unavailable without WebGL. Architecture JSON is still available.",
      );
      return;
    }
    setStatus("Preparing export…");
    window.dispatchEvent(new CustomEvent("oma-export", { detail: kind }));
  };
  const updateBoard = (key: keyof BoardConfig, value: number) =>
    s.set({ board: { ...s.board, [key]: value } });
  const fullscreen = () => {
    if (!document.fullscreenEnabled || !root.current?.requestFullscreen) {
      setStatus("Fullscreen is not supported in this browser context.");
      return;
    }
    const operation = document.fullscreenElement
      ? document.exitFullscreen()
      : root.current?.requestFullscreen();
    void operation?.catch(() =>
      setStatus("Fullscreen is not supported in this browser context."),
    );
  };
  return (
    <div className="workbench" ref={root}>
      <header className="main-header">
        <a className="brand" href="./" aria-label="OMA architecture workbench">
          <span className="brand-symbol">
            <i />
            <i />
            <i />
          </span>
          <strong>OMA</strong>
          <span className="brand-description">
            Optical Motherboard
            <br />
            Architecture
          </span>
        </a>
        <div className="workspace-title">
          <span className="workspace-divider" />
          Architecture workbench
          <span className="version">Research build 0.1</span>
        </div>
        <div className="header-actions">
          <span className="concept-tag">Conceptual architecture</span>
          <div className="export-control">
            <button
              aria-label="Export"
              className="primary-button"
              onClick={() => setExportOpen(!exportOpen)}
              aria-expanded={exportOpen}
            >
              <Icon name="download" />
              Export<span>⌄</span>
            </button>
            {exportOpen && (
              <div className="export-menu">
                {[
                  ["png", "PNG screenshot"],
                  ["png-hd", "High-resolution PNG"],
                  ["glb", "3D model · GLB"],
                ].map(([kind, label]) => (
                  <button key={kind} onClick={() => kind && exportScene(kind)}>
                    {label}
                  </button>
                ))}
                <button
                  onClick={() => {
                    exportConfiguration();
                    setExportOpen(false);
                    setStatus("Architecture configuration exported.");
                  }}
                >
                  Architecture JSON
                </button>
              </div>
            )}
          </div>
        </div>
      </header>
      <div className="workspace-bar">
        <div className="project-location">
          <span>OMA</span>
          <span>/</span>
          <strong>Hybrid optical motherboard</strong>
        </div>
        <span className="research-notice">
          Proposed design. No experimentally validated hardware.
        </span>
      </div>
      <div className="workbench-body">
        <aside className="left-panel">
          <div className="panel-tabs">
            <button
              className={tab === "layers" ? "active" : ""}
              onClick={() => setTab("layers")}
            >
              <Icon name="layers" />
              Layers
            </button>
            <button
              className={tab === "components" ? "active" : ""}
              onClick={() => setTab("components")}
            >
              <Icon name="cube" />
              Components
            </button>
          </div>
          <div className="left-scroll">
            {tab === "layers" ? (
              <PCBLayerExplorer />
            ) : (
              <section className="component-list">
                <h2>Board components</h2>
                <p className="muted text-sm">
                  Select an endpoint or interface.
                </p>
                {components.map((c) => (
                  <button
                    key={c.id}
                    className={s.selected === c.id ? "active" : ""}
                    onClick={() => s.select(c.id)}
                  >
                    <span>{c.shortName}</span>
                    <small>{c.subsystem}</small>
                  </button>
                ))}
              </section>
            )}
            <section className="flow-controls">
              <div className="section-title">
                <h2>Data communication</h2>
                <span className="optical-dot" />
              </div>
              <label htmlFor="flow">Logical data flow</label>
              <select
                id="flow"
                value={s.flow}
                onChange={(e) => s.set({ flow: e.target.value as FlowMode })}
              >
                {flowOptions.map((f) => (
                  <option key={f.value} value={f.value}>
                    {f.label}
                  </option>
                ))}
              </select>
              <div className="playback-row">
                <button
                  className="play-button"
                  onClick={() => s.set({ playing: !s.playing })}
                  disabled={s.reducedMotion || s.mode === "conventional"}
                >
                  <Icon name={s.playing ? "pause" : "play"} />
                  {s.playing ? "Pause" : "Play"}
                </button>
                <label htmlFor="speed">Speed</label>
                <select
                  id="speed"
                  value={s.speed}
                  onChange={(e) => s.set({ speed: Number(e.target.value) })}
                >
                  {[0.5, 1, 2, 4].map((n) => (
                    <option key={n} value={n}>
                      {n}×
                    </option>
                  ))}
                </select>
              </div>
              <div className="wavelength-row">
                <span>Channel color</span>
                <div>
                  {["#55d6e0", "#9ba7ef", "#d6bd78"].map((c) => (
                    <button
                      key={c}
                      aria-label={`Channel color ${c}`}
                      aria-pressed={s.wavelength === c}
                      className={s.wavelength === c ? "chosen" : ""}
                      style={{ background: c }}
                      onClick={() => s.set({ wavelength: c })}
                    />
                  ))}
                </div>
              </div>
              <details>
                <summary>Active pathways</summary>
                {opticalLinks.map((l) => (
                  <label className="check-row" key={l.id}>
                    <input
                      type="checkbox"
                      checked={s.activeLinks.includes(l.id)}
                      onChange={() =>
                        s.set({
                          activeLinks: s.activeLinks.includes(l.id)
                            ? s.activeLinks.filter((id) => id !== l.id)
                            : [...s.activeLinks, l.id],
                        })
                      }
                    />
                    {l.name}
                  </label>
                ))}
              </details>
              <label className="check-row">
                <input
                  type="checkbox"
                  checked={s.reducedMotion}
                  onChange={(e) =>
                    s.set({ reducedMotion: e.target.checked, playing: false })
                  }
                />
                Reduced motion
              </label>
              <p className="note">
                Pulses show logical movement. Channel colors are identifiers,
                not physical wavelengths.
              </p>
            </section>
            <section className="geometry-controls">
              <details>
                <summary>Geometry & rendering</summary>
                <p className="note">
                  Dimensions rescale an illustrative layout; placement is not
                  fabrication-validated.
                </p>
                {(
                  [
                    {
                      key: "widthMm",
                      label: "Board width (mm)",
                      min: 220,
                      max: 280,
                      step: 1,
                    },
                    {
                      key: "depthMm",
                      label: "Board depth (mm)",
                      min: 280,
                      max: 340,
                      step: 1,
                    },
                    {
                      key: "bendRadiusMm",
                      label: "Bend trim (mm)",
                      min: 2,
                      max: 10,
                      step: 0.5,
                    },
                    {
                      key: "clearanceMm",
                      label: "Display clearance (mm)",
                      min: 1,
                      max: 3,
                      step: 0.1,
                    },
                  ] as const
                ).map((control) => (
                  <label className="config-field" key={control.key}>
                    {control.label}
                    <input
                      type="number"
                      min={control.min}
                      max={control.max}
                      step={control.step}
                      value={s.board[control.key]}
                      onChange={(e) => {
                        const n = Number(e.target.value);
                        if (
                          Number.isFinite(n) &&
                          n >= control.min &&
                          n <= control.max
                        )
                          updateBoard(control.key, n);
                      }}
                    />
                  </label>
                ))}
                <label className="config-field">
                  Rendering quality
                  <select
                    value={s.quality}
                    onChange={(e) =>
                      s.set({ quality: e.target.value as typeof s.quality })
                    }
                  >
                    <option value="adaptive">Adaptive</option>
                    <option value="low">Low</option>
                    <option value="high">High</option>
                  </select>
                </label>
              </details>
            </section>
          </div>
          <div className="ownership">
            © 2026 Kadhiravan EG
            <br />
            <span>All Rights Reserved</span>
          </div>
        </aside>
        <main className="viewport-column">
          <div className="viewport-toolbar">
            <div className="mode-switch" aria-label="Architecture comparison">
              <button
                className={s.mode === "oma" ? "active" : ""}
                onClick={() => s.set({ mode: "oma" })}
              >
                OMA optical
              </button>
              <button
                className={s.mode === "conventional" ? "active" : ""}
                onClick={() => s.set({ mode: "conventional" })}
              >
                Conventional
              </button>
            </div>
            <label className="label-toggle">
              <input
                type="checkbox"
                checked={s.labels}
                onChange={(e) => s.set({ labels: e.target.checked })}
              />
              Labels
            </label>
            <button
              className="icon-button"
              aria-label="Fullscreen"
              title="Fullscreen"
              onClick={fullscreen}
            >
              <Icon name="expand" />
            </button>
          </div>
          <div id="oma-scene" className="scene-wrap" data-testid="scene">
            <MotherboardScene onStatus={onStatus} />
            <div className="scene-heading">
              <p>
                {s.mode === "oma"
                  ? "Optical-first architecture"
                  : "Electrical interconnect baseline"}
              </p>
              <h1>Hybrid motherboard</h1>
              <span>
                {s.board.widthMm} × {s.board.depthMm} mm · Illustrative layout
              </span>
            </div>
            <div className="scene-badge">
              <span
                className={s.mode === "oma" ? "optical-dot" : "electrical-dot"}
              />
              {s.mode === "oma"
                ? "OCF / PRL visible"
                : "Selected copper routes"}
            </div>
            <div className="scene-compass">
              <span>Y</span>
              <i />
              <b>X</b>
              <em>Z</em>
            </div>
            <div className="scene-help">
              Drag to orbit<span>·</span>Scroll to zoom<span>·</span>Right-drag
              to pan
            </div>
          </div>
          <div className="camera-bar">
            <div className="camera-buttons">
              {(
                [
                  { id: "isometric", name: "Isometric", icon: "cube" },
                  { id: "top", name: "Top", icon: "top" },
                  { id: "side", name: "Side", icon: "side" },
                ] as const
              ).map((p) => (
                <button
                  key={p.id}
                  className={s.cameraPreset === p.id ? "active" : ""}
                  onClick={() => s.setCamera(p.id)}
                >
                  <Icon name={p.icon} />
                  {p.name}
                </button>
              ))}
              <button
                aria-label="Reset camera"
                title="Reset camera"
                onClick={() => s.setCamera("reset")}
              >
                <Icon name="reset" />
              </button>
            </div>
            <div className="camera-save">
              <button
                onClick={() => {
                  window.dispatchEvent(new Event("oma-save-camera"));
                  setStatus("Camera saved for this session.");
                }}
              >
                Save view
              </button>
              <button
                disabled={!s.savedCamera}
                onClick={() => s.setCamera("saved" as CameraPreset)}
              >
                Restore
              </button>
            </div>
          </div>
          <div className="legend-bar">
            <span>
              <i className="cyan" />
              Optical data
            </span>
            <span>
              <i className="amber" />
              Electrical power
            </span>
            <span>
              <i className="gray" />
              Electrical control
            </span>
            <small>Routes shown at enlarged scale</small>
          </div>
        </main>
        <aside className="right-panel">
          <ComponentInspector />
          <section className="simulation-import">
            <div className="section-title">
              <h2>Simulation data</h2>
              <span>JSON</span>
            </div>
            <p>{s.simulation ? s.simulation.scenario : "No results loaded"}</p>
            <p className="note">
              Import output from the OMA Python simulator. Values are never
              inferred from the 3D model.
            </p>
            <input
              type="file"
              ref={fileInput}
              accept=".json,application/json"
              hidden
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                try {
                  if (file.size > 5_000_000)
                    throw new Error(
                      "Use a JSON result file smaller than 5 MB.",
                    );
                  const result = parseSimulation(JSON.parse(await file.text()));
                  s.set({ simulation: result });
                  setStatus(
                    `Loaded ${result.links.length} simulated link(s) from ${result.scenario}.`,
                  );
                } catch (error: unknown) {
                  setStatus(
                    error instanceof Error
                      ? error.message
                      : "Could not load simulation data.",
                  );
                } finally {
                  e.target.value = "";
                }
              }}
            />
            <button
              className="import-button"
              onClick={() => fileInput.current?.click()}
            >
              <Icon name="download" />
              Import simulation JSON
            </button>
            {s.simulation && (
              <button
                className="clear-button"
                onClick={() => s.set({ simulation: null })}
              >
                Clear results
              </button>
            )}
          </section>
        </aside>
      </div>
      <footer className="status-bar">
        <span role="status" aria-label="Workbench status" aria-live="polite">
          {status}
        </span>
        <span>Research visualization · Not a hardware specification</span>
      </footer>
    </div>
  );
}
