# Initial foundation and 3D workbench verification

Date: 2026-12-04. Local checks actually executed, not CI run claims.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.

| Check | Observed result |
|---|---|
| Python 3.14.10 editable installation | Passed |
| Python 3.14.10 `pytest -q` | 29 passed |
| Python 3.12.15 isolated wheel installation and tests | 29 passed |
| Ruff lint / format | Passed |
| Strict mypy (`src`, target 3.12) | Passed, 7 source files |
| `oma validate scenarios` | 6 validated |
| Selected CLI scenario | JSON and CSV written; simulated status retained |
| Full benchmark | 7 link records across 6 scenarios; CSV/JSON, distance/BER sweeps, break-even and 6 PNG charts generated |
| Source and wheel build | `oma_sim-0.1.0.tar.gz`, `oma_sim-0.1.0-py3-none-any.whl` built |
| TypeScript strict check | Passed |
| ESLint, Prettier check | Passed |
| Vitest | 17 passed |
| Playwright | 4 passed |
| Vite production build | Passed; bundle size warning described below |
| npm dependency audit | 0 vulnerabilities reported at check time |
| Input handling review | No raw HTML injection/eval/credential assignment patterns found in application source; invalid input tests pass |
| Ownership preservation | Original HEAD README remains byte-for-byte prefix; All Rights Reserved notice present |
| Git whitespace check | Passed |

## What tests establish

Python tests independently calculate electrical/optical propagation, loss, raw
capacity, useful throughput, power and energy; packet-success/retry arithmetic;
idle/outage behavior; invalid parameters; graph routing, switching delays,
shared capacity and failures; reproducibility; config provenance, safe result
filenames and CLI exports. BER sensitivity is checked for monotonic delivered rate.

Visualization tests check board envelopes, route endpoints, a 3–4–5 analytical
route-length example, pulse/curve correspondence, layers, state changes, schema
validation, nullable unavailable metrics, endpoint matching and technology mode.

Browser checks use an installed Chromium-based Brave 158 browser through
`PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/opt/brave-bin/brave` with software rendering.
The default download was unnecessary after the existing browser was discovered;
CI is configured to install Playwright Chromium. Browser coverage includes:

- Canvas initializes, major component labels appear, and pointer picking selects
  the accelerator in top view.
- Camera presets, session camera save availability, layer hide/show and exploded
  separation, architecture comparison and component inspection work.
- Pulses change the canvas when played; reduced motion disables playback.
- Actual Python JSON loads; absent/mismatched records remain unavailable; malformed
  JSON produces an error without fabricated fallback performance.
- PNG and high-resolution PNG downloads have valid headers and expected relative
  dimensions. GLB has the glTF binary header, more than 20 meshes, POSITION
  attributes and a named optical route node. Configuration JSON preserves routes
  and conceptual status.
- Mobile width 390 px has no horizontal document overflow, with usable inspection.
- Forced WebGL initialization failure preserves inspector and component controls.

The desktop and exploded views were visually inspected. Substrate translucency
and border outlines were adjusted to expose paths, and a portal initialization
issue affecting the first component label was corrected and regression-tested.

## Practical limits

These checks verify software and arithmetic, not hardware or scientific fidelity.
No optical motherboard, protocol bridge, physical bend, crossing or thermal design
has been experimentally validated. Every default numerical parameter is hypothetical.

The main production JS bundle is approximately 1.20 MB minified / 340 kB gzip;
Vite emits its default >500 kB chunk warning. GLB exporter code loads separately.
No hardware FPS or mobile GPU performance guarantee was measured. Software-rendered
browser tests establish behavior, not sustained laptop rendering performance.
CI workflows are authored but were not run on GitHub during this session.

Generated results, environment snapshot, plots and local screenshots are under
ignored `results/`; build products and node_modules are also ignored. No release,
deployment, remote upload or repository visibility change was performed.
See [limitations](research/limitations.md) and [next research milestones](roadmap.md).

VERDICT: PASS

## Section layout revision

The simultaneous sidebars were replaced with six task sections and a single
contextual panel. Browser coverage additionally checks default Overview, absence
of unrelated controls, visibility/animation state preservation across sections,
and the identity of the Canvas element throughout navigation. Existing picking,
exports, imports, mobile inspection and WebGL fallback checks were adapted to the
new navigation. See the current Playwright suite for executable assertions.

Section revision verification: TypeScript, ESLint, Prettier and production build
passed; 17 Vitest tests and all 5 Playwright browser tests passed. Local workbench
responded HTTP 200. The existing Vite bundle-size warning remains.

VERDICT: PASS

## Camera framing revision and final milestone checks

Responsive camera framing accounts for board dimensions, exploded stack height
and horizontal/vertical field of view. The Fit board action recenters after manual
pan/zoom. Analytical projection tests cover all board bounding-box corners across
mobile, square and wide aspect ratios, assembled/exploded views and camera presets.
The browser export/control suite exercises the Fit board action.

Current suite: 29 Python tests, 19 visualization unit tests and 5 browser tests.
The initial software milestone is implemented; physical calibration and hardware
validation remain outstanding. This report records local verification; hosted CI
status must be assessed separately from local results.
