# Target A A1: separately armed LED branch

**Design candidate, not released, wired or tested.** This alternate replaces
the paralleled XOR outputs in the existing A1 review, not the A0 circuit.
It does not solve the optical link qualification, the analog rail-good
combination or the receiver readiness gate. No fabrication or connection
to a powered endpoint is authorized.

## Circuit decision

The reference XOR topology uses three push-pull outputs in parallel. Its
static output drop is an imperfect proxy for the LED current, and driving
the cathode high while independently removing anode power can reverse-bias
the transmitter. Instead, review a single noninverting open-drain stage
and an independent high-side switch used only to arm the LED current path.
This removes the active cathode-high drive and the paralleled gate current
sharing assumption. It also makes the data and arm controls distinct.

```text
B3.3 -> LED arm switch -> LED_FEED -> Rlim -> LED_A -> AFBR TX LED -> LED_K
                                               |                  |
                                               +--- Rshunt -------+
                                                                  |
                                                           open-drain Y
                                                                  |
                                                                 GND
```

Rlim is the only feed into the LED branch. No peaking capacitor, parallel
resistor bypass, or pull-up from an independently live supply is fitted.
Rshunt is connected directly across the LED, downstream of Rlim, not
to the unswitched B rail. LED_FEED has its own bleed and discharges when
disarmed. The open-drain stage is itself powered from B3.3; the receiver
remains supplied separately from the filtered B rail in the
[split-rail candidate](target-a-a1-power-state-review.md).

### Pin-level alternate for review

| Part | Pin | Candidate net |
|---|---:|---|
| TPS22918DBVR, SOT-23-6 | 1 VIN | B3.3, local input bypass at least 1 uF effective |
| | 2 GND | Local signal return |
| | 3 ON | LED_ARM, active high, hardware-held low on disarm/ramp |
| | 4 CT | Open initially (slew timing still to qualify) |
| | 5 QOD | LED_FEED for local discharge; review QOD current/capacitance |
| | 6 VOUT | LED_FEED; no external driven rail |
| Nexperia 74LVC1G07GW, SOT353-1 | 1 NC | Unconnected |
| | 2 A | TXU0202 B1Y, biased idle-high to B3.3 only |
| | 3 GND | Local signal return |
| | 4 Y | LED_K, single open-drain sink |
| | 5 VCC | B3.3, local bypass |
| AFBR-1521CZ | 1 | LED_A |
| | 2 | LED_K |
| | 3, 4 | Local signal return |
| | 5, 8 | Local chassis, separate grounding review |

Sources: [TI TPS22918 SLVSD76C §§5, 6.3, 6.5, 6.6, 8.3.2-3, 10](https://www.ti.com/lit/ds/symlink/tps22918.pdf),
[Nexperia 74LVC1G07 Rev.18 §§3, 6-11](https://assets.nexperia.com/documents/data-sheet/74LVC1G07.pdf),
[Broadcom pub-005771 pp.6-11](https://docs.broadcom.com/doc/pub-005771).
Do not mix pin numbers with different packages or use a push-pull substitute.
The LED_ARM driver is deliberately not connected to an MCU GPIO: it must
come from the still-open hardware qualification and deliberate arm stage.

| Powered valid assumptions | LED_ARM | TX input | Intended LED state |
|---|---|---|---|
| B stable, arm withheld | Low | Either | Feed disconnected, no steady illumination intended |
| B stable, armed | High | High/idle | Sink released; residual light still needs measurement |
| B stable, armed | High | Low | Sink on, passive series current limit |
| Brownout, reset, unknown | Must go low | Unknown | Trial invalid, discharge/inhibit to be verified |

## Passive current ceiling independent of the LED forward-voltage row

Start review with Rlim = 150 ohm, whose **total** tolerance budget must
keep it between 148.5 and 151.5 ohm over the validated conditions. The
1% initial resistor tolerance alone is not that whole budget: temperature,
aging and self-heating must also be covered by the chosen part. Assuming
DC B3.3 <= 3.465 V, no driven output, no stored energy, no negative cathode
voltage, and an intact series resistance, the entire branch current is
at most 3.465 / 148.5 = 23.333 mA even with a shorted LED. The maximum
DC Rlim dissipation under those assumptions is 3.465^2 / 148.5 =
80.85 mW. Choose a resistor with a derated rating above this bound;
a nominal 0.25 W rating is only a screening choice. A candidate
family is [Vishay TNPW1206 e3](https://www.vishay.com/docs/28758/tnpw_e3.pdf),
with 0.1% initial tolerance and 25 ppm/K TCR options. At an assumed
resistor-body range 0-85 C relative to 25 C, initial + TCR alone use
0.1% + 0.15% = 0.25% of the proposed 1% budget; the remaining
0.75% is not evidence for lifetime stability or self-heating. Check
exact orderable value, mounting and rated-power/temperature derating
before selecting it. The same bound
would reach 30 mA at 4.455 V across Rlim; this is **not** a permitted
supply voltage. If the rail or resistance is outside its assumed
interval, the bound no longer holds.

This materially differs from relying on a 1.4-2.3 V diode forward-drop
row that only applies over 3-30 mA. The bound covers continuous low
data and does not use the vendor's short peaking exception. It does
not cover transient overshoot, reverse voltage, resistor short,
external drive, thermal damage, or the optical bright limit.

A proposed 2.2 kohm shunt (total 1% interval) carries roughly
0.64-1.06 mA at the stated 1.4-2.3 V LED row. It diverts branch
current, so measuring Rlim alone cannot establish LED current.
Directly record differential voltage across Rlim and the shunt:
I_LED = V_Rlim/Rlim - V_LED/Rshunt in static conduction, with
the actual resistance/uncertainty and any other node leakage.
During edges the capacitive branch currents must be accounted for;
the static subtraction does not measure instantaneous junction current.

The Nexperia single output has a 24 mA sink test at VCC=3.0 V with
VOL <= 0.55 V through 85 C (0.80 V through 125 C), and a 50 mA
limiting-value output current. The latter is not a design operating
rating. The passive ceiling falls below the 24 mA test current, but
the test is at a specified rail/current and is not a whole circuit
voltage bound. The 3.3 V candidate therefore still needs actual
conditioned input thresholds, sink voltage, supply and thermal review.
With independent illustrative corners 3.135-3.465 V, 0-0.55 V sink
drop, 0-0.02 V switch drop, 1.4-2.3 V LED drop, and the above resistor
intervals, the total branch expression spans about 1.75-13.91 mA
before shunt subtraction. The low corner is outside the diode row,
so no minimum useful optical output follows. Even a nominal 10 mA
is not a 250-kbaud dynamic guarantee. Do not advance to 30 mA to
meet the 5-Mbaud specified peak condition.

## Why disarm is not yet proven

TPS22918 has active-high ON with VIH >= 1 V and VIL <= 0.5 V for
VIN between 1 and 5.5 V. A 10 kohm local ON pulldown is a proposed
default; its driver off-leakage and actual logic must be budgeted.
The published ON leakage row is at VIN=5.5 V and the shutdown
current row at VOUT=0 V; neither is an arbitrary-collapse bound.
The vendor specifies that QOD gets weaker as VIN collapses and
must not be externally driven. A local independent 10 kohm
LED_FEED bleeder is proposed, in addition to QOD, to avoid relying
only on its behavior after VIN removal. Source timing at 3.3 V with
a fixed test load/capacitor is typical, not a maximum disarm time.
Use the switch to arm a trial, never to modulate 250-kbaud data.

The open-drain stage specifies power-off leakage at VCC=0 and
powered-off output-state leakage at a 5.5 V test supply. Do not
transfer these directly to an intermediate brownout or infer darkness.
The shunt gives a passive equalization path across the LED, but
its turn-off speed depends on the actual coupled node capacitances,
LED charge, sink output transition and source impedance. Even an
illustrative isolated 100 pF/500 pF capacitance with Rshunt=2222 ohm
gives 90% decay times of 0.512/2.558 us, respectively, versus the
4 us ideal UART bit. Those capacitances are not characterized
device limits. The component logic propagation time is not optical
turn-off delay. Measure actual waveform, pulse-width distortion,
off-state emission and receiver output rather than extrapolating
from the logic datasheet.

The rail monitor also cannot certify uninterrupted valid voltage.
For TPS3703A4330 the published 30 us maximum assertion delay is
conditioned on 5% SENSE overdrive with specified test conditions
([TI SBVS249B p.7](https://www.ti.com/lit/ds/symlink/tps3703.pdf#page=7)).
Applied to nominal 3.168/3.432 V threshold edges, that overdrive
is 3.0096 V falling / 3.6036 V rising, already outside the receiver
recommended range. The 3.5 us glitch-immunity figure is typical.
A quiet RESET log is not proof of a continuously valid filtered
receiver rail. 30 us is 7.5 nominal bits, not a bound on total
inhibit latency or number of corrupt bits.

## Review and hold points

This alternate removes one ambiguous current-sharing path and separates
physical LED feed from data drive. It still needs the exact rail monitor,
arm latch/default-low logic, reverse and startup paths, QOD limits and
TXU OE coordination. Before any optical trial, obtain independent
time-aligned observations of B3.3, filtered RX, LED_ARM/RESET, LED_FEED,
LED_A, LED_K, actual drive and RX signals, covering both powered-off
directions and intermediate rails. Establish measured continuous-drive
current, off-state output, 0x00/0x55/0xFF patterns, calibrated optical
bright/weak margins and receiver readiness at 250 kbaud. Record acquisition
coverage and uncertainty, then start a fresh diagnostic epoch. The
existing six A1 gates remain open; the connection register is unchanged.

The [optical metrology review](../verification/target-a-optical-metrology.md)
separates the DC calibration transfer, fast pulse extrema and off-state
measurement; it supplies no physical evidence for this candidate.
