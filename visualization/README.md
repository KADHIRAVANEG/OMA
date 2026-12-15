# OMA architecture workbench

Interactive 3D research illustration. Copyright © 2026 Kadhiravan EG.
**All Rights Reserved.** No commercial CAD models, third-party image assets or
experimental hardware claims. Run locally; no hosting or publication is configured.

```bash
cd visualization
npm ci
npm run dev
```

Open the printed localhost URL. Node 22+ is recommended. The model uses React 19,
TypeScript, Vite, Three.js, Fiber, Drei, Tailwind CSS and Zustand. The lockfile pins
installed versions. It loads no remote fonts, images or 3D assets. A WebGL2-capable
browser with hardware acceleration is recommended; unsupported rendering shows a
fallback while the component inspector remains available.

Use mouse/touch to orbit, wheel/pinch to zoom, right-drag to pan. Select parts or
routes; use Components for a keyboard-accessible list. View presets, camera reset,
session camera save/restore, labels, layers, comparison and exploded view are in
the workbench. Play starts logical data animation; reduced motion pauses pulses.
Geometry settings change illustrative dimensions/curvature/clearance display.

Generate actual simulation results from the repository root:

```bash
python -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/oma run scenarios/short-optical.yaml --output results
```

Import `results/short-optical.json` using **Import simulation JSON**, select
**Processor → accelerator**, and view analytical metrics. Default parameters are
hypothetical, not measurements. Other routes show unavailable unless matching
results exist. To add a result, define a scenario link with exactly the route ID,
source/destination and proper technology. Conventional mode needs an electrical
record with the same route ID. No hardcoded illustrative performance is shown.

The Export menu downloads PNG, high-resolution PNG, current visible GLB mesh
geometry and architecture JSON. PNG excludes HTML labels/UI; GLB is static and
uses scene millimeter numbers (scale 0.001 in meter workflows). UI animation and
annotations are not exported. See [scene specification](../docs/architecture/3d-architecture.md).

```bash
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
npx playwright install chromium
# Requires ../results/short-optical.json generated above:
npm run test:browser
```

Tests cover route geometry, pulse correspondence, board bounds, state changes,
strict simulation imports, controls, downloads and mobile layout. Browser tests
use software rendering flags for environments without a GPU; they do not certify
laptop performance. `npm run preview` serves the production build.

Add components to `src/data/components.ts` with a unique ID, role, assumptions and
limitations; choose or implement geometry in `ComponentAssembly.tsx`. Add routes
to `opticalLinks.ts` with existing endpoint IDs, points and a layer. Update tests
and review apparent crossings/clearances manually. No route is manufacturing-safe
merely because it renders. See [routing](../docs/architecture/optical-routing.md)
and [layer model](../docs/architecture/pcb-layer-model.md).

Dependencies remain under their own licenses. Before redistributing a bundle,
review installed license files and retain required attribution. React/React DOM,
Three.js, Fiber, Drei, Zustand, Vite and Tailwind are installed separately; no
third-party source or CAD assets are vendored. See repository NOTICE.md.

For a preinstalled Chromium-based browser, browser tests also accept
`PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/path/to/browser npm run test:browser`.
Local verification used this override; CI installs Playwright Chromium.

## Focused workbench sections

Use the navigation below the project header to switch between Overview,
Components, Layers, Data flow, Simulation and Settings. Only one task panel is
shown at a time. The 3D scene stays mounted, retaining its camera and board state.
Clicking a component or route opens Components; detailed interfaces and engineering
notes expand on demand. Simulation contains JSON import and a result-pathway picker.
On mobile, swipe the navigation horizontally to reach all six sections.

If manual pan or zoom moves the board out of view, use **Fit board** in the camera
bar. Presets adapt to the viewport aspect ratio and exploded layer spacing.

## Blender figures and Vercel

The Overview panel includes two Blender illustrations under **Blender research
figures**. Editable sources and generation instructions are in
[`blender/`](blender/README.md). The web build serves optimized WebP renders;
it does not serve the editable Blender file, research drafts, or hardware CAD.

For a Vercel project linked to this repository, use **Vite** with Root Directory
`visualization`, install command `npm ci`, build command `npm run build`, and
output directory `dist`. This is a static site and needs no environment variables.

The workbench uses the official repository Light Key logo and SVG favicon.
Canonical artwork lives in `docs/branding/light-key/`; browser-served copies are
in `visualization/public/branding/`. Preserve the SVGs and synchronize copies when
updating approved branding. Ownership and All Rights Reserved notices apply.

The engineering review interface uses a consolidated graphite stylesheet, compact
model register and responsive projected camera framing. Design rationale and
Unslop attribution are in [visual-design.md](../docs/architecture/visual-design.md).

**Blueprint** provides five selectable blue vector sheets: top and isometric
CM5/carrier illustrations with a separate proposed OMA adapter, a logical
integration drawing, and the two original CM5IO Rev 2 mechanical fit-check pages.
Numbered callouts link to readable connection notes. Zoom, Fit sheet, mobile
panning, and selected-sheet SVG download are available. The integration and board
illustrations are proposed, with no verified Pi bridge or assigned pins.

Original mechanical pages were converted with Poppler `pdftocairo -svg`; CSS
changes only their display colors. Download original PDF preserves the exact
source bytes for printing at Actual size. Screen zoom is not a print scale or
fabrication approval. Source: `docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf`,
recovered from repository branch `docs/oma-project-files`. That PDF describes a
mounting gauge, not a validated electrical board. See the
[integration scope](../docs/interfaces/raspberry-pi-oma-integration.md) for limitations.
Regenerate the original board illustrations with
`python3 visualization/scripts/build_board_blueprints.py` from the repository root.
