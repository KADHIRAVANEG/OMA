# Optical routing representation

All paths are conceptual. Route control points are millimeters in X/Z; the
selected photonic layer supplies Y. Curves are tangent-connected line and
quadratic Bézier segments. The bend control is a requested tangent trim distance,
clamped to 45% of the two neighboring segment lengths. It is **not a certified
minimum physical bend radius**. A quadratic curve does not have constant radius.
Changing board aspect ratio further changes curvature in display coordinates.

Routes are actual `TubeGeometry` meshes. Straight segments, rounded turns,
endpoint branching, two optical layers and coupling markers are represented.
Apparent shared branches indicate logical connectivity only, not a validated
passive splitter or contention-free optical junction. Vertical columns illustrate
inter-layer/package coupling; they do not specify a fabricated vertical waveguide.

Selected routes show a configurable clearance envelope. This is a visual review
aid, not a DRC pass. The viewer does not ensure nonintersecting routes or enforce
clearance to packages, vias, other routes or board edges. Any overlap is unresolved
and must be reviewed before physical design. Crossings on separate layers do not
prove feasible optical transitions; same-layer overlaps require redesign or a
characterized crossing/switch. Coupling, crossing and bend losses require measured
parameters in the simulator's fixed/coupling budgets. No arbitrary bend or crossing
is assumed physically valid by the simulation.

Pulses use normalized arc-length samples of the **same curve** as the tube. Their
speed is a UI parameter in cycles/second, unrelated to propagation speed. The
source/destination order sets motion direction and a cone marker indicates it.
The multi-endpoint mode animates several independently defined paths; capacity,
arbitration and contention are not simulated in the renderer. Channel colors
identify logical channels; they do not represent visible optical wavelengths or
prove WDM functionality. Power and control traces remain electrical.

Conventional comparison hides optical routes and displays selected paired copper
routes at the corresponding logical connections. These are not impedance-controlled
trace layouts and show only a subset of motherboard routing. No routing density,
power, latency or superiority conclusion can be derived from visual differences.
