import { useLayoutEffect, useRef, useState } from "react";

const root = import.meta.env.BASE_URL + "blueprints/";
const sheets = [
  {
    title: "Board illustration - top view",
    description: "CM5 carrier + separate OMA adapter · illustrative placement",
    file: "oma-pi-board-top.svg",
  },
  {
    title: "Board illustration - isometric",
    description: "Original line drawing · proposed OMA extension",
    file: "oma-pi-board-isometric.svg",
  },
  {
    title: "Raspberry Pi + OMA connections",
    description: "Proposed logical integration · no assigned pins",
    file: "oma-pi-integration.svg",
  },
  {
    title: "Outline & scale check",
    description: "A4 landscape · original print template",
    file: "cm5io-rev2-sheet-1.svg",
  },
  {
    title: "Dimensions & mounting holes",
    description: "Nominal millimeter dimensions · reference drawing",
    file: "cm5io-rev2-sheet-2.svg",
  },
];

/** Proposed integration drawing alongside unchanged mechanical PDF conversions. */
export function BlueprintViewer() {
  const viewport = useRef<HTMLDivElement>(null);
  const [fitWidth, setFitWidth] = useState(800);
  const [sheet, setSheet] = useState(1);
  const [zoom, setZoom] = useState(100);
  const [loadFailed, setLoadFailed] = useState(false);
  const current = sheets[sheet - 1]!;
  const boardSheet = sheet <= 2;
  const ratio = boardSheet ? 1400 / 800 : 841.89 / 595.276;
  useLayoutEffect(() => {
    const element = viewport.current;
    if (!element) return;
    const update = () => {
      const styles = getComputedStyle(element);
      const width =
        element.clientWidth -
        parseFloat(styles.paddingLeft) -
        parseFloat(styles.paddingRight);
      const height =
        element.clientHeight -
        parseFloat(styles.paddingTop) -
        parseFloat(styles.paddingBottom);
      // Keep sheet text legible on phones; pan the drawing instead of shrinking it.
      const minimum = matchMedia("(max-width: 760px)").matches ? 980 : 240;
      setFitWidth(Math.max(minimum, Math.min(width, height * ratio)));
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, [ratio]);
  return (
    <section className="blueprint-workspace" aria-label="2D blueprint viewer">
      <header className="blueprint-header">
        <div>
          <p>Engineering drawings</p>
          <h1>Raspberry Pi + OMA blueprint</h1>
          <span>CM5 carrier study with a separate optical extension</span>
        </div>
        <div className="blueprint-downloads">
          <a
            className="blueprint-download blueprint-download-primary"
            href={root + current.file}
            download
          >
            Download current SVG
          </a>
          <a
            className="blueprint-download"
            href={root + "OMA-CM5-R2-PRINT-BLUEPRINT.pdf"}
            download
          >
            Download original PDF
          </a>
        </div>
      </header>
      <div className="blueprint-controls">
        <label>
          Drawing sheet
          <select
            aria-label="Drawing sheet"
            value={sheet}
            onChange={(e) => {
              setSheet(Number(e.target.value));
              setLoadFailed(false);
              setZoom(100);
              viewport.current?.scrollTo(0, 0);
            }}
          >
            {sheets.map((item, index) => (
              <option key={item.file} value={index + 1}>
                {index + 1}. {item.title}
              </option>
            ))}
          </select>
        </label>
        <p className="blueprint-pan-hint">
          Scroll inside the drawing to inspect the full sheet
        </p>
        <div className="blueprint-zoom">
          <button
            aria-label="Zoom out blueprint"
            disabled={zoom <= 50}
            onClick={() => setZoom(Math.max(50, zoom - 25))}
          >
            −
          </button>
          <output aria-live="polite">{zoom}%</output>
          <button
            aria-label="Zoom in blueprint"
            disabled={zoom >= 300}
            onClick={() => setZoom(Math.min(300, zoom + 25))}
          >
            +
          </button>
          <button onClick={() => setZoom(100)}>Fit sheet</button>
        </div>
      </div>
      <div className="blueprint-review">
        <div
          className="blueprint-canvas"
          ref={viewport}
          tabIndex={0}
          aria-label="Scrollable blue drawing sheet"
        >
          <div
            className="blueprint-paper"
            style={{
              width: loadFailed
                ? "min(100%, 560px)"
                : `${(fitWidth * zoom) / 100}px`,
            }}
          >
            {loadFailed ? (
              <div role="alert" className="blueprint-load-error">
                <p className="blueprint-register">Drawing unavailable</p>
                <h2>This drawing could not be loaded</h2>
                <p>
                  Retry the request, choose another sheet, or use the original
                  PDF.
                </p>
                <button onClick={() => setLoadFailed(false)}>
                  Retry drawing
                </button>
              </div>
            ) : (
              <img
                onError={() => setLoadFailed(true)}
                src={root + current.file}
                style={
                  sheet <= 3
                    ? { filter: "none", mixBlendMode: "normal" }
                    : undefined
                }
                alt={`Blue 2D blueprint: ${current.title}. ${current.description}.`}
                draggable={false}
              />
            )}
          </div>
        </div>
        <aside className="blueprint-notes" aria-label="Drawing notes">
          <p className="blueprint-register">
            {boardSheet
              ? "OMA-INT-002 / Rev A"
              : sheet === 3
                ? "OMA-INT-001 / Rev A"
                : "CM5IO / Rev 2 reference"}
          </p>
          <h2>{boardSheet ? "Connection key" : "Drawing scope"}</h2>
          {boardSheet ? (
            <ol>
              {[
                ["CM5 module", "Processor and local memory remain electrical."],
                [
                  "Electrical interface",
                  "Proposed data and control path. Carrier pins are unassigned.",
                ],
                [
                  "OMA bridge",
                  "Level conversion, framing and timing require design review.",
                ],
                [
                  "Optical TX / RX",
                  "HFBR-1521Z and HFBR-2521Z prototype candidates.",
                ],
                [
                  "Optical fiber pair",
                  "Separate transmit and receive paths to a remote endpoint.",
                ],
              ].map(([name, detail], index) => (
                <li key={name}>
                  <span className="blueprint-key-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <div>
                    <h3>{name}</h3>
                    <p>{detail}</p>
                  </div>
                </li>
              ))}
            </ol>
          ) : (
            <p>
              {sheet === 3
                ? "Logical integration only. No verified Pi bridge or assigned pins."
                : "Original mechanical fit-check drawing. Print the original PDF at Actual size and verify its 50 mm scale check."}
            </p>
          )}
          <div className="blueprint-review-status">
            <h3>Proposed · unverified</h3>
            <p>
              {boardSheet
                ? "Placement is illustrative. Power and ground remain electrical. The bridge and optical budget are unresolved."
                : "No electrical layout or fabrication approval. Screen zoom is not physical print scale."}
            </p>
          </div>
          {boardSheet && (
            <p className="blueprint-safety-note">
              No direct 5 V connection to Pi GPIO
            </p>
          )}
        </aside>
      </div>
      <footer className="blueprint-caption">
        <strong>
          Sheet {sheet} / {sheets.length} · {current.title}
        </strong>
        <span>
          {boardSheet
            ? "Illustrative board study · not a pinout or fabrication drawing"
            : "Reference only · not approved for fabrication"}
        </span>
      </footer>
    </section>
  );
}
