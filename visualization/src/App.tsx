import { BlueprintViewer } from "./components/BlueprintViewer";
import { useCallback, useEffect, useRef, useState } from "react";
import { MotherboardScene } from "./components/MotherboardScene";
import { PCBLayerExplorer } from "./components/PCBLayerExplorer";
import { Icon } from "./components/Icon";
import {
  ComponentBrowser,
  FlowControls,
  GeometrySettings,
  OverviewPanel,
  SimulationPanel,
} from "./components/WorkbenchPanels";
import {
  workbenchSections,
  type WorkbenchSection,
} from "./data/workbenchSections";
import { useArchitecture } from "./hooks/useArchitecture";
import { exportConfiguration } from "./lib/exports";
import type { CameraPreset } from "./types";
export default function App() {
  const s = useArchitecture();
  const [status, setStatus] = useState(
    "Ready. Select a component to inspect its role.",
  );
  const [section, setSection] = useState<WorkbenchSection>("overview");
  const [exportOpen, setExportOpen] = useState(false);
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
  useEffect(
    () =>
      useArchitecture.subscribe((state, previous) => {
        if (
          state.selected &&
          state.selectionRevision !== previous.selectionRevision
        )
          setSection("components");
      }),
    [],
  );
  return (
    <div className="workbench" ref={root}>
      <header className="main-header">
        <a className="brand" href="./" aria-label="OMA architecture workbench">
          <picture className="brand-artwork">
            <source
              media="(max-width: 600px)"
              srcSet="./branding/oma-light-key-symbol-dark.svg"
            />
            <img
              className="brand-logo"
              src="./branding/oma-light-key-dark.svg"
              alt="OMA: Optical Motherboard Architecture"
            />
          </picture>
        </a>
        <div className="workspace-title">
          Architecture review
          <span className="workspace-subtitle">
            Optical Motherboard Architecture
          </span>
        </div>
        <div className="header-actions">
          <span className="concept-tag">Concept model</span>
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
      <nav className="section-navigation" aria-label="Workbench sections">
        {workbenchSections.map((item) => (
          <button
            key={item.id}
            aria-current={section === item.id ? "page" : undefined}
            className={section === item.id ? "active" : ""}
            onClick={() => setSection(item.id)}
          >
            {item.label}
          </button>
        ))}
      </nav>
      <div
        className={`workbench-body sectioned-workbench ${section === "blueprint" ? "blueprint-active" : ""}`}
      >
        {section === "blueprint" && <BlueprintViewer />}
        <main className="viewport-column" hidden={section === "blueprint"}>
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
              <button
                className="fit-board-button"
                onClick={() => s.setCamera("fit")}
              >
                <Icon name="expand" />
                Fit board
              </button>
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
        <aside
          className="section-panel"
          hidden={section === "blueprint"}
          aria-label={`${workbenchSections.find((item) => item.id === section)?.label} section`}
        >
          <div className="section-content" key={section}>
            {section === "overview" && (
              <OverviewPanel onNavigate={setSection} />
            )}
            {section === "components" && <ComponentBrowser />}
            {section === "layers" && <PCBLayerExplorer />}
            {section === "flow" && <FlowControls />}
            {section === "simulation" && (
              <SimulationPanel onStatus={onStatus} />
            )}
            {section === "settings" && <GeometrySettings />}
          </div>
          <div className="section-ownership">
            © 2026 Kadhiravan EG <span>All Rights Reserved</span>
          </div>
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
