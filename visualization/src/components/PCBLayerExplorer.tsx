import { layers } from "../data/architecture";
import { useArchitecture } from "../hooks/useArchitecture";
export function PCBLayerExplorer() {
  const visible = useArchitecture((s) => s.visible),
    toggle = useArchitecture((s) => s.toggleLayer);
  const explosion = useArchitecture((s) => s.explosion),
    set = useArchitecture((s) => s.set);
  const mode = useArchitecture((s) => s.mode);
  return (
    <section className="layer-explorer">
      <div className="section-title">
        <h2>Layer explorer</h2>
        <span>7 layers</span>
      </div>
      <p className="muted text-sm">Inspect the proposed hybrid stack.</p>
      <div className="layer-list">
        {layers.map((layer) => (
          <label
            key={layer.id}
            className={`layer-row ${visible[layer.id] ? "" : "off"}`}
          >
            <input
              type="checkbox"
              checked={visible[layer.id]}
              onChange={() => toggle(layer.id)}
              aria-label={`Show ${layer.name}`}
            />
            <i style={{ background: layer.color }} />
            <span>
              <strong>{layer.name}</strong>
              <small>{layer.description}</small>
            </span>
            <span className="visibility-icon">
              {visible[layer.id] ? "◉" : "○"}
            </span>
          </label>
        ))}
      </div>
      {mode === "conventional" && (
        <p className="note">
          Optical geometry is omitted in conventional mode.
        </p>
      )}
      <div className="slider-heading">
        <label htmlFor="explosion">Layer separation</label>
        <output>{Math.round(explosion * 100)}%</output>
      </div>
      <input
        id="explosion"
        type="range"
        min="0"
        max="1"
        step=".01"
        value={explosion}
        onChange={(e) => set({ explosion: Number(e.target.value) })}
      />
      <div className="button-pair">
        <button
          className={explosion === 0 ? "active" : ""}
          onClick={() => set({ explosion: 0 })}
        >
          Assembled
        </button>
        <button
          className={explosion === 1 ? "active" : ""}
          onClick={() => set({ explosion: 1 })}
        >
          Exploded
        </button>
      </div>
      <p className="note">
        Layer order and spacing are conceptual. No fabrication stack-up is
        specified.
      </p>
    </section>
  );
}
