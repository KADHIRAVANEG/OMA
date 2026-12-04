# Target A electrical and digital interface

Authoritative source: Arduino Mega 2560 Rev3 official pinout,
https://content.arduino.cc/assets/Pinout-Mega2560rev3_latest.pdf (page 1).
Selected purchased board: A000067; verify genuine board/revision before wiring.

| Adapter J2 | Net | Endpoint board header | Direction |
|---|---|---|---|
| 1 | TXD | D18 / TX1 / PD3 | Endpoint → adapter |
| 2 | RXD | D19 / RX1 / PD2 | Adapter → endpoint |
| 3 | GND | GND | Common reference within each endpoint/adapter pair |

Endpoint USB powers only the endpoint; adapter power is separate. Never connect
its 5-V output to the endpoint 5-V rail. Connect ground first; keep UART disconnected
until both sides are powered and stable. Hot-plug/back-power immunity is not designed.
250000 baud, 8N1, idle high. In SN75451B the AND output truth table is high/off when
both inputs are high; a tied-high enable gives LED-off for idle-high data. Illumination
pulls receiver output low, preserving the binary logic sense end-to-end. Verify on
scope before protocol tests. Receiver pin 4 is the internal pull-up terminal, not
its VCC pin: VCC is pin 3. Retaining pins 5/8 remain electrically unconnected.

Clock/reset/USB/ICSP use the purchased board's documented implementation. Programming
uses its normal bootloader or documented ICSP; no FPGA package pins are assigned.
A reset hold and 500-ms startup delay precede traffic. Prototype serial diagnostics
are electrical and local; only the payload crosses the optical links.
