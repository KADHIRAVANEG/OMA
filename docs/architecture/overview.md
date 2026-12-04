# Proposed architecture

OMA is a conceptual hybrid architecture, not a manufactured motherboard.
Logical flow: electronic endpoint → PAL → EOI → OCF over PRL → EOI → PAL → endpoint.
OLM manages link state; HECL supplies electrical initialization and control.
Power delivery, computation and local timing remain electrical.

These are responsibility boundaries, not chip, connector, PCB, or pin assignments.
Physical embodiments could use discrete fiber, board waveguides or photonic packages;
none is selected. The simulator represents links as directed traffic resources on
an undirected graph. It does not implement a protocol stack or these controllers.

See [subsystems](subsystems.md), [interfaces](interfaces.md),
[assumptions](../research/assumptions.md), and [model equations](../research/models.md).
Hardware designs beyond generic concepts require maintainer review before disclosure.
