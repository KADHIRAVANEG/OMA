# Research limitations report

All outputs are analytical simulations from hypothetical inputs. No hardware has
been manufactured or measured by this milestone. Unit tests verify arithmetic and
software behavior, not scientific fidelity. No protocol compliance, manufacturability,
patent novelty, energy superiority or fixed-FPS rendering claim is made.

Missing physics: frequency-domain channel response, reflections, impedance, jitter,
crosstalk, eye opening, coherent optical effects, modal dispersion, polarization,
nonlinearities, receiver sensitivity, laser RIN, temperature-dependent drift,
thermal coupling and fabrication variation. Neither SI efficiency nor BER is
inferred from physical geometry. A single lumped budget cannot replace measurements.

Missing systems behavior: queues, traffic correlations, finite buffers, FEC,
ACK transport, bounded retries, burst faults, recovery intervals, clock recovery,
training, coherency and a real PAL implementation. Topology metrics count logical
edges/hops rather than physical route congestion; mixed-media graph routing and
system-wide component power aggregation are not implemented. Components may share
lasers/controllers in reality, so summing independent link powers can double count.

Example scenarios are explorations rather than calibrated benchmarks. Distance
sweeps hold power and BER fixed and expose only configured loss-budget failure.
No automatically inferred break-even extrapolation beyond the sampled range exists.

3D dimensions, fins, routing widths, couplers and stack spacing are illustrations.
The renderer does not solve optical bend radius, crossing loss, electrical clearances,
thermal limits, shielding or mechanical compatibility. Colors identify logical
channels, not visible physical wavelengths; animated speed is unrelated to c/n.
GLB and PNG exports are research illustrations, not manufacturing deliverables.
Detailed potentially patentable designs require maintainer review before disclosure.
