# Interactive architecture workbench

Copyright © 2026 Kadhiravan EG. All Rights Reserved.

The model is a conceptual architecture illustration using original procedural
geometry. It contains no downloaded CAD, commercial motherboard layout, pinout,
validated optical design or standards compliance claim. Supplied reference images
informed general appearance only and are not redistributed.

## Scene architecture

React, TypeScript and Vite host React Three Fiber / Three.js. Drei supplies orbit
controls, HTML annotations, a reference grid and adaptive DPR. Zustand owns the
view state; local Tailwind/CSS defines the workbench. No backend or remote data
service is required. React 19 / Fiber 9 pairing follows the
[renderer installation guide](https://r3f.docs.pmnd.rs/getting-started/installation).

`src/data/components.ts` defines component identity, placement, dimensions,
responsibilities and disclosure limitations. `opticalLinks.ts` defines endpoint
IDs, route points, optical layer and logical flow modes. Geometry, inspection,
animation and configuration exports use these definitions. Geometry does not
produce performance estimates.

Right-handed coordinates: X spans board width, Z spans board depth, Y is upward.
Origin is the board center. **One scene unit is one millimeter**. GLB export retains
these scene numbers; consumers must interpret them as millimeters or scale by
0.001 for meter-based workflows. The default 244 × 305 mm envelope is ATX-inspired,
not a mechanically compliant ATX design; mounting positions are illustrative.
All component dimensions and positions are engineering illustration assumptions.
No verified socket or module dimensions are supplied.

Processor and accelerator sit on the left, memory on the right, management and
storage below. EOI modules sit beside payload endpoints. Power delivery and
external connector envelopes remain electrical. The memory route terminates at
a hypothetical bridge; it does not imply direct optical DRAM or DDR support.
CPU cooling and accelerator fins identify thermal regions but are not simulations.

Board dimension controls rescale the complete layout in X/Z. They do not repack
components, preserve circular curvature under nonuniform scaling, or verify
mechanical clearances. Route radius is specified before this display transform.
Geometry uses low segment counts and instanced repeated fins/chips. Frame updates
move pulses through refs without writing global state. React/Fiber owns geometry
cleanup; the shared unit box lives for the app lifetime. No fixed FPS is promised.
Adaptive DPR reacts to orbit interaction; manual low quality uses DPR 1. Reduced
motion is initialized from browser preference and can be changed by the user.
Animation starts paused.

## Interaction and data

Orbit, pan and zoom use mouse/touch controls. Camera presets and save/restore are
session-only. Board parts and routes support pointer selection and hover; the
component list is the keyboard-accessible alternative. Labels, individual layers,
active paths, design comparison, layer separation, colors and logical flows are
local state. Fullscreen depends on browser support. WebGL failure leaves the
inspector and imports usable; context loss reports a recovery message.

JSON import accepts simulator schema 1. Link fields: `id`, `source`, `destination`,
`link_type` (electrical/optical), `distance_m`, `raw_bandwidth_bps`,
`useful_throughput_bps`, `latency_s`, `total_power_w`,
`energy_per_useful_bit_j`, `loss_db`, `validation_status`.
Only `simulated_unvalidated` is accepted. Numbers must be finite/nonnegative;
latency/energy may be null for unavailable links. Duplicate IDs and useful rates
above raw capacity are rejected. Import validates shape and basic ranges, not the
scientific provenance of arbitrary files. No import is automatically trusted as
hardware evidence. Files remain local and are limited to 5 MB.

A record is shown only when its ID **and technology** match the selected route and
comparison mode. Unmatched routes show unavailable. Scene and simulation distance
are deliberately independent: geometry is not a measured route. The existing
Python export is the adapter contract; extra fields are ignored. `cpu-gpu` is
present in example outputs; other scene routes remain unavailable unless a
scenario explicitly defines their link IDs.

## Export boundaries

PNG captures the 3D canvas via an offscreen render target; high resolution uses
up to 2× the current drawing buffer with longest side capped at 4096 pixels. HTML
labels, inspectors and UI are omitted. Readback is flipped to image coordinates;
temporary render targets are restored/disposed. Exports use browser downloads.
GLB uses [Three.js GLTFExporter](https://threejs.org/docs/) on the architecture
group only: actual meshes/materials, current visibility, component transforms,
layer separation and current pulse positions. It excludes grid, camera, HTML
labels, UI, custom animation behavior and simulation metadata. Transparency can
look different in other viewers. No animation track or manufacturing information
is exported. Instanced meshes may use exporter instancing extensions.

Architecture JSON preserves source definitions, dimensions, visible layers,
active paths, separation, channel color, comparison mode and saved camera.
It is a review artifact, not an importable CAD format or saved-state loader.

## Section organization

The workbench has six focused sections: Overview, Components, Layers, Data flow,
Simulation and Settings. One contextual panel is mounted at a time beside the
persistent Canvas. Selecting a component or route opens its inspector, including
when the same part is selected again. Component selection uses an explicit event
revision in the store; changing the simulation result picker updates the selected
route without navigating away from Simulation. Detailed engineering notes are
expandable. Camera, imported results, geometry, visibility and animation settings
are preserved across section changes. The mobile navigation scrolls horizontally.

Camera framing projects the board envelope, tallest components and exploded
layers onto the camera basis, retaining an annotation margin. Both horizontal and vertical field of view constrain the fit.
Presets refit when viewport dimensions, board size or layer separation change.
**Fit board** recenters the view after manual zoom/pan while retaining the current
view direction. Manually saved camera positions are restored as recorded.
