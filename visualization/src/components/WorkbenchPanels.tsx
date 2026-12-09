import { useRef, lazy, Suspense, useEffect } from "react";
import { useArchitecture } from "../hooks/useArchitecture";
import { components } from "../data/components";
import { layers } from "../data/architecture";
import { opticalLinks } from "../data/opticalLinks";
import { parseSimulation } from "../lib/simulation";
import { Icon } from "./Icon";
import { ComponentInspector } from "./ComponentInspector";
import type { BoardConfig, FlowMode } from "../types";
import type { WorkbenchSection } from "../data/workbenchSections";
const flowOptions: { value: FlowMode; label: string }[] = [
  { value: "cpu-gpu", label: "CPU → Accelerator" },
  { value: "cpu-memory", label: "CPU → Memory bridge" },
  { value: "cpu-storage", label: "CPU → Storage" },
  { value: "gpu-memory", label: "Accelerator → Memory" },
  { value: "multi", label: "Multi-endpoint communication" },
];
export function FlowControls() {
  const s = useArchitecture();
  return (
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
        Pulses show logical movement. Channel colors are identifiers, not
        physical wavelengths.
      </p>
    </section>
  );
}
export function GeometrySettings() {
  const s = useArchitecture();
  const updateBoard = (key: keyof BoardConfig, value: number) =>
    s.set({ board: { ...s.board, [key]: value } });
  return (
    <section className="geometry-controls">
      <div className="settings-fields">
        <h2>Geometry & rendering</h2>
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
                if (Number.isFinite(n) && n >= control.min && n <= control.max)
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
      </div>
    </section>
  );
}
export function ComponentBrowser() {
  const selected = useArchitecture((s) => s.selected),
    select = useArchitecture((s) => s.select);
  return (
    <div className="component-browser">
      <div className="panel-intro">
        <h2>Components & interfaces</h2>
        <p>Pick a part on the board or choose one below.</p>
      </div>
      <label className="component-picker" htmlFor="component-picker">
        Component
        <select
          id="component-picker"
          aria-label="Component"
          value={
            components.some((c) => c.id === selected) ? (selected ?? "") : ""
          }
          onChange={(e) => select(e.target.value || null)}
        >
          <option value="">Choose a component</option>
          {components.map((c) => (
            <option key={c.id} value={c.id}>
              {c.shortName} · {c.name}
            </option>
          ))}
        </select>
      </label>
      <ComponentInspector />
    </div>
  );
}
export function SimulationPanel({
  onStatus,
}: {
  onStatus: (message: string) => void;
}) {
  const s = useArchitecture();
  const fileInput = useRef<HTMLInputElement>(null);
  const setStatus = onStatus;
  return (
    <div>
      {" "}
      <section className="simulation-import">
        <div className="section-title">
          <h2>Simulation data</h2>
          <span>JSON</span>
        </div>
        <p>{s.simulation ? s.simulation.scenario : "No results loaded"}</p>
        <p className="note">
          Import output from the OMA Python simulator. Values are never inferred
          from the 3D model.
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
                throw new Error("Use a JSON result file smaller than 5 MB.");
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
      <div className="simulation-pathway">
        <label htmlFor="result-pathway">Result pathway</label>
        <select
          id="result-pathway"
          value={
            opticalLinks.some((l) => l.id === s.selected)
              ? (s.selected ?? "")
              : ""
          }
          onChange={(e) => s.set({ selected: e.target.value || null })}
        >
          <option value="">Choose a pathway</option>
          {opticalLinks.map((l) => (
            <option key={l.id} value={l.id}>
              {l.name}
            </option>
          ))}
        </select>
      </div>
      {opticalLinks.some((l) => l.id === s.selected) && (
        <ComponentInspector metricsOnly />
      )}
    </div>
  );
}
const BlenderModelViewer = lazy(() => import("./BlenderModelViewer"));

export function OverviewPanel({
  onNavigate,
  blenderModel,
  setBlenderModel,
  galleryRequest,
}: {
  onNavigate: (section: WorkbenchSection) => void;
  blenderModel: "original" | "cm5" | null;
  setBlenderModel: (model: "original" | "cm5" | null) => void;
  galleryRequest: number;
}) {
  const gallery = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    if (galleryRequest > 0 && gallery.current) {
      gallery.current.open = true;
      gallery.current.scrollIntoView({ block: "nearest" });
    }
  }, [galleryRequest]);
  const assetRoot = import.meta.env.BASE_URL + "figures/";
  const modelUrl =
    assetRoot +
    (blenderModel === "cm5" ? "oma-cm5-carrier.glb" : "oma-exploded.glb");
  return (
    <section className="overview-panel">
      <span className="overview-mark">
        <Icon name="cube" />
      </span>
      <h2>Explore the architecture</h2>
      <p>
        A proposed motherboard with optical data pathways and electrical power
        and control.
      </p>
      <p className="overview-hint">
        Rotate the board, zoom in, or click a component to learn about its role.
      </p>
      <div className="overview-facts">
        <div>
          <strong>{components.length}</strong>
          <span>Component groups</span>
        </div>
        <div>
          <strong>{opticalLinks.length}</strong>
          <span>Optical pathways</span>
        </div>
        <div>
          <strong>{layers.length}</strong>
          <span>Conceptual layers</span>
        </div>
      </div>
      <div className="overview-actions">
        <button onClick={() => onNavigate("layers")}>
          <Icon name="layers" />
          <span>
            <strong>Explore the layers</strong>
            <small>Separate the hybrid board stack</small>
          </span>
        </button>
        <button onClick={() => onNavigate("flow")}>
          <Icon name="play" />
          <span>
            <strong>Follow the data</strong>
            <small>Animate logical communication</small>
          </span>
        </button>
        <button onClick={() => onNavigate("simulation")}>
          <Icon name="download" />
          <span>
            <strong>Inspect simulation results</strong>
            <small>Load your Python model output</small>
          </span>
        </button>
      </div>
      <details className="research-disclosure blender-gallery" ref={gallery}>
        <summary>Blender research figures</summary>
        <p>
          Cyan marks proposed optical data routes and amber marks retained
          electrical connections. Neither is a measurement or a fabrication
          drawing.
        </p>
        <div className="blender-gallery-actions">
          <button
            type="button"
            aria-expanded={blenderModel === "original"}
            onClick={() =>
              setBlenderModel(blenderModel === "original" ? null : "original")
            }
          >
            {blenderModel === "original"
              ? "Hide Blender 3D model"
              : "Open Blender 3D model"}
          </button>
          <button
            type="button"
            aria-expanded={blenderModel === "cm5"}
            onClick={() =>
              setBlenderModel(blenderModel === "cm5" ? null : "cm5")
            }
          >
            {blenderModel === "cm5"
              ? "Hide Raspberry Pi carrier"
              : "Open Raspberry Pi carrier"}
          </button>
          <a href={modelUrl} download>
            Download GLB
          </a>
        </div>
        {blenderModel && (
          <Suspense fallback={<p role="status">Loading the Blender viewer…</p>}>
            {blenderModel === "cm5" && (
              <p>
                Raspberry Pi Compute Module 5 carrier proposal. The 160 × 90 mm
                envelope matches the CM5 IO Board; the green module placement,
                amber electrical paths, and cyan optical expansion are
                conceptual.
              </p>
            )}
            <BlenderModelViewer
              key={blenderModel}
              modelUrl={modelUrl}
              layerControls={blenderModel === "original"}
            />
          </Suspense>
        )}
        <figure>
          <a href={import.meta.env.BASE_URL + "figures/oma-exploded.webp"}>
            <img
              src={import.meta.env.BASE_URL + "figures/oma-exploded.webp"}
              alt="Exploded OMA concept with electronic components above separate cyan optical and amber electrical layers."
              width={1600}
              height={1080}
              loading="lazy"
            />
          </a>
          <figcaption>Exploded hybrid architecture</figcaption>
        </figure>
        <figure>
          <a href={import.meta.env.BASE_URL + "figures/oma-link.webp"}>
            <img
              src={import.meta.env.BASE_URL + "figures/oma-link.webp"}
              alt="Processor and accelerator linked through electrical-to-optical and optical-to-electrical conversion, with electrical power retained."
              width={1600}
              height={1080}
              loading="lazy"
            />
          </a>
          <figcaption>One proposed processor-to-accelerator link</figcaption>
        </figure>
      </details>
      <details className="research-disclosure">
        <summary>Research status & limitations</summary>
        <p>
          This model is conceptual. Component dimensions, coupling, optical
          bends and layer spacing require physical validation. Animation is
          logical, and no commercial protocol compatibility is implied.
        </p>
      </details>
    </section>
  );
}
