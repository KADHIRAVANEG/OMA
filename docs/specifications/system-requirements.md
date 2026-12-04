# Initial system requirements and verification

| Requirement | Implemented evidence / boundary |
|---|---|
| Python ≥3.12 installable package | pyproject.toml; editable and wheel smoke checks |
| Explicit units and provenance | Link validation; six YAML files; parameters retained in JSON |
| Electrical/optical comparisons | Shared definitions, normalization in break-even output |
| Determinism | Analytical and repeated-run unit tests; fixed graph-layout seed |
| Five topology forms | Routing, capacity, shared-medium and failure tests |
| Local reproducibility | CLI CSV/JSON, distance sweep, six figure types |
| Proprietary ownership | Original README plus LICENSE/NOTICE; no publication automation |
| Interactive 3D | React/Fiber geometry, selection, camera, layers and route-following pulses |
| Honest data display | Validated schema-1 JSON; unavailable state by default |
| Exports | Local PNG, high-resolution PNG, GLB meshes and configuration JSON |
| Automation | Python and visualization checks/builds; no deployment/release |

No hardware throughput, latency, power or protocol target is specified until a
measured reference and endpoint contract exist. Acceptance is software behavior,
not validation of the architecture's physical feasibility.
