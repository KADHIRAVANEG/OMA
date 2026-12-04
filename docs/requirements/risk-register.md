# Hardware risk register

| Risk | Severity | Mitigation / open evidence |
|---|---|---|
| Receiver overdrive on short fiber | High | Budget upper power limit as well as sensitivity; measure launched/received power and adjust current; release blocked |
| Datasheet optical limits at 60 mA differ from resistor-driven corners | High | Measure current and optical power; do not reuse 60-mA guarantee outside its conditions |
| TTL low-level drive margin depends on endpoint loading | High | Scope actual input low/high against TI limits; review board-level drive characteristics |
| Unverified fitted footprints and sourcing | High | Current supplier drawing overlay, pin-1 review, sample fit before assembly authorization |
| Regulator accuracy/ripple is condition-dependent | High | Verify 4.75–5.25 V dynamically; typical regulation figures are not a hard rail guarantee |
| Back-power through UART when one side is off | High | Common-ground-first and prescribed power order; disconnect UART for unpowered adapter; add qualified isolation if hot-plug becomes required |
| Optical link mistaken for CPU/DDR compatibility | High | Custom byte test only; explicit PAL dependency in Target B |
| UART drops misreported as low BER | High | Keep erasures/sequence gaps/framing errors separate; BER acceptance requires zero such events |
| Proprietary disclosure / prior art incomplete | High | No hardware commits/push or release until maintainer disclosure review |
| Uncontrolled soldering or optical exposure | Medium | Keep port caps in place during approved process; enclosed LED modules; no direct viewing; no substitution of lasers |
| Process and manufacturing capability unknown | High for B | No embedded waveguide fabrication claim; require vendor coupon/process evidence |
