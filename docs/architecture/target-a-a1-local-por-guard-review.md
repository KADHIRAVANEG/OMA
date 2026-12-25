# Target A A1: local glitch-free POR guard feasibility

**Source and conditional analysis only.** The
[dual-window monitor review](target-a-a1-dual-window-review.md)
still needs proof that trial-qualification logic remains
inactive during B3.3 power-up/down and partial-power states.
The previous supervisor output is only guaranteed low down
to its published minimum supply, not through arbitrary
power collapse. A local POR supplement could reduce the
gap, but it cannot replace the independent B window, the
A5/RX window monitors, deliberate arm latch, or separate
LED inhibition and power-off checks.

## Candidate and source constraints

The [ADI MAX16161/MAX16162 data sheet, Rev 4, March 2024](https://www.analog.com/media/en/technical-documentation/data-sheets/max16161-max16162.pdf)
(pp. 7-8, 13, 15-18, 20, 22) describes an open-drain
reset output with a known state down to zero supply under
its stated conditions. This is attractive for B-local
startup/reset qualification. In contrast to the general
marketing description, the electrical table and footnotes
explicitly restrict pull-up voltage and supply slews.
Those conditions must hold before applying the state
guarantee.

A concrete listed part is **MAX16161NDK300+T** (p. 22,
4-bump WLP, nominal 3.00 V VCC threshold, 100 ms nominal
reset timeout, active-low manual reset). Source p. 13
assigns A1 reset, A2 supply, B1 manual reset, B2 return.
Use its own B-local supply for sensing and a B-local
pull-up reference in a review fixture. Tie manual reset
to its own valid rail for the normal inactive state if
that topology is selected; an independent deliberate
trial-arm path is still required. This is an evaluated
option, not a released footprint, procurement or wiring
instruction.

| Nominal threshold | Guaranteed falling threshold range (+/-1.5%) | Covers 3.135 V B policy floor? |
| ---: | ---: | :--- |
| 3.00 V, listed part | 2.955000-3.045000 V | No |
| 3.15 V, selector grid | 3.102750-3.197250 V | No |
| 3.20 V, selector grid | 3.152000-3.248000 V | Yes, falling threshold only |

The listed 3.00 V choice has overlap with the main
monitor's powered region but cannot enforce the B policy
floor. 3.20 V is a conditional threshold grid option, not
a verified listed orderable variant or complete solution.
It still has no overvoltage detection, and its guaranteed
release threshold is not established by the 1% typical
hysteresis row. The 100 ms timer table gives 75-125 ms
at the stated conditions; small or rapid faults cannot
be declared detected from the delay row measured at
2.5% overdrive. Receiver readiness is not proved by the
timer.

## Why a separate live pull-up is rejected

The source maximum pull-up is 1.8 times VCC up to
2.0 V VCC and 3.6 V above that (p. 7 and p. 17).
For a constant 3.3 V external pull-up, VCC must be at
least 3.3/1.8 = 1.833333 V below the 2 V transition:

| Supervisor VCC | Max specified pull-up | Same-rail pull-up | Independent 3.3 V pull-up |
| ---: | ---: | :---: | :---: |
| 0 V | 0 V | within | outside |
| 1.0 V | 1.8 V | within | outside |
| 2.0 V | 3.6 V | within | within |
| 3.3 V | 3.6 V | within | within |
| 3.465 V | 3.6 V | within | within |

The same-rail arrangement avoids that particular
constraint over the nominal B policy range, but not
arbitrary overvoltage above 3.6 V on that rail.
The separate live pull-up cannot be qualified at
B-off or at some intermediate levels just because an
absolute maximum rating is higher. This distinction
also precludes treating this part as a direct
level-translator enable from the other powered rail.

The p. 7 reset-low limit of 0.4 V is given for
3.3 V pull-up with 10 kohm. The p. 17 discussion
recommends 100 kohm for limiting sink load.
Neither statement qualifies a node also carrying the
LTC2962 weak internal pull-up, a separate B supervisor,
other leakage, logic thresholds or stored charge.
At minimum, bound the complete sink current against
the actual applicable reset-output specification;
do not connect a live rail to the shared reset node.
B-local reset, TXU OE, LED arm and receiver/translator
safe idle remain separate design requirements.

## Supply transition conditions

Footnote 2 requires slew above 0.004 mV/us for slow
power cycles; footnote 3 calls for blackout slew below
10 mV/us. Page 18 recommends filter review for
transients above 3 mV/us and over 500 mV excursion.
These are different source conditions, not universal
dynamic characterization. The following ideal
linear examples only illustrate the limits:

| 3.3 V excursion time | Slew (mV/us) | Slow-cycle note satisfied | Blackout note satisfied | Large/fast filter review |
| ---: | ---: | :---: | :---: | :---: |
| 1 s | 0.0033 | no | yes | no |
| 500 ms | 0.0066 | yes | yes | no |
| 1 ms | 3.3 | yes | yes | yes |
| 100 us | 33 | yes | no | yes |

The source conditions are strict at the boundaries.
Even an average slope inside both limits does not
bound the local slope of a nonlinear measured waveform.
An added RC filter changes when the supervisor sees the
fault; do not add the application suggestion to the
qualified path without rechecking fault assertion
and recovery. No source curves or simulation demonstrate
the actual B rail slew or the complete inactive state.

Reproduce the exact threshold grid, pull-up ceiling
and linear-slew checks:

```sh
python -m oma.a1_local_por_guard
pytest -q tests/test_a1_local_por_guard.py
```

## Engineering decision

Retain the 3.00 V part only as a **candidate supplemental
B-local POR guard**, not a substitute window supervisor.
Do not use an independent live pull-up. Require actual
B startup/blackout waveform and shared-node sink,
assertion and release qualification before selecting
a circuit. The previous A5 divider off-feed, receiver
rail, optical dark/peak, and current gates all remain
open. The nominal B rail and external transmitter
arm behavior are not physical observations. No board
fabrication or compliance claim follows.

A [separate POR-to-MR cascade review](target-a-a1-por-mr-cascade-review.md)
evaluates a distinct local reset-input net, rather than joining
supervisor outputs. Its low-level margin and power-state gates
remain open.
