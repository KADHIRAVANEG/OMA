# Two-target engineering architecture

```mermaid
flowchart LR
 A[Endpoint A: documented UART] --> PA[PAL framing / PRBS / CRC]
 PA --> DA[EOI driver + enclosed LED TX]
 DA --> FA[OCF: POF A to B]
 FA --> RB[EOI RX with integrated detector and amplifier]
 RB --> PB[PAL checker / diagnostics]
 PB --> B[Endpoint B]
 B --> DB[EOI driver + LED TX B]
 DB --> FB[OCF: POF B to A]
 FB --> RA[EOI RX A]
 RA --> A
 P[HECL: protected regulated power, local ground] --> DA
 P --> RA
 O[OLM: counters, timeout, reset, status] --> PA
 O --> PB
```

Target A PRL is removable fiber, not embedded waveguide. The receiver already
integrates detector and amplifier; no unsupported custom TIA is designed. The
LED transmitter does not require a separate optical modulator. No WDM or switch
is present in this first build, so no switching capacity/latency advantage is claimed.

Each adapter has protected bench DC input, regulator module, local decoupling,
TTL LED driver, current-setting resistor, optical receiver, probe pads and power
indicator. Reset, oscillator, program/debug and USB diagnostics belong to the
purchased endpoint board. They are explicitly not duplicated or invented here.
The two endpoints use independent documented oscillators; UART recovers timing
per byte. No motherboard-wide clock or coherency transport is implemented.

OLM is firmware-based: receive framing/overrun counters, sequence diagnostics,
timeout and controlled start/stop. PAL is a custom test framing protocol, not
PCIe/DDR translation. Transparent binary voltage signaling through the optical
channel does not make arbitrary commercial protocols compatible.

Target B logical payload roles map to prototype EOI/OLM/PAL responsibilities;
rate, protocol, error control, training, electrical levels, clocks, power and
physical medium all require new characterization before scaling.
