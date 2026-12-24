# Target A A1: reverse-protected regulator and damped receiver-filter alternate

**Review candidate, not a wiring or fabrication release.** This evaluates
a specific fixed regulator and a passive filter alternate. It is not a
native PCB, a transient regulator simulation, a hardware measurement,
or a replacement for the independent rail monitor/arm gates.

## Regulator decision

The earlier [LT1763 candidate](target-a-a1-power-state-review.md) gives
3.22-3.38 V under its stated full-range conditions, with very little
headroom in the TPS3703A4330 guaranteed recovery interval (approximately
3.215697-3.380712 V). A damped receiver filter would consume more of that
headroom. A promising review alternative is **ADP7102ARDZ-3.3-R7**,
the fixed 3.3 V SOIC_N_EP variant listed in Analog Devices'
[ADP7102 Rev. E, Tables 1-5 and ordering guide](https://www.analog.com/media/en/technical-documentation/data-sheets/adp7102.pdf).
It is a 300 mA regulator; maximum current is not the assumed receiver
load. Table 1 specifies -2/+1% fixed voltage accuracy across the stated
input, load and junction temperature limits (VIN at least VOUT+1 V,
1 mA < IOUT < 300 mA, -40 to 125 C TJ). Thus the unfiltered B source
static interval is 3.234-3.333 V. Even using the upper 3.333 V endpoint
plus 1 V, a proposed minimum 4.75 V adapter leaves 0.417 V for
upstream drop before loss of the specified headroom. This is not proof
that the adapter or connector maintains that voltage under load.

The minimum regulator load must remain above 1 mA. As in the existing
candidate, 2.2 kohm with total tolerance +/-1% on the unfiltered B node
draws at least 3.234/2222 = 1.455 mA while regulated. A second local
bleeder at the filtered node assists discharge but adds to filter load.
The 300 mA capability does not guarantee safe fault current: the
datasheet current-limit threshold is 450-750 mA when VOUT is reduced
to 90% of its typical value, not a low-current protective gate. At
5.25 V input, 3.234 V output and a hypothetical 50 mA delivered B load,
pass-element dissipation alone is 100.8 mW, before quiescent power;
at 300 mA it is 604.8 mW. The 48.5 C/W SOIC thermal metric assumes a
specified four-layer reference board, not the proposed prototype.
Validate actual ground currents, thermal layout and current protection.

### Pin-level review boundaries

| Pin (fixed SOIC_N_EP) | Candidate net |
|---|---|
| 1 VOUT | Unfiltered B3.3, local output capacitor |
| 2 SENSE | B3.3 at the unfiltered regulation point |
| 3, 6 GND and exposed pad | Local signal ground plane |
| 4 NC | No connection |
| 5 EN/UVLO | Local adapter VIN for initially reviewed auto-start; no cross-domain drive |
| 7 PG | Unconnected initially |
| 8 VIN | Actual adapter local 5 V input, local bypass |

The vendor recommends 1 uF or greater local input/output capacitance,
checking effective capacitance >0.7 uF over all conditions and ESR
0.001-0.2 ohm as specified in Table 2. The existing B/output-filter
capacitors must be selected for actual DC bias, temperature, tolerance,
layout, regulator loop stability and load response. Do not move the
regulator sense point beyond the filter without a new stability review.

ADP7102's reverse protection switches the PFET body/gate when the
output exceeds input by the described 55 mV threshold (p.17);
Table 1 gives 5 uA maximum input reverse *current* at EN=GND,
VIN=0, VOUT=20 V over temperature. That is a different condition
from our 3.3 V retained-output transient. Do not extrapolate it to
every ramp, any EN state or all paths of the whole adapter.
Unlike a part with an output<=input+0.3 V pin rating, this device
has separate VIN/VOUT absolute ratings in Table 3, but the other
pin limits remain important: EN and PG must not exceed VIN.
In particular, a PG pull-up to a retained B rail during VIN=0 would
violate the stated pin rating despite the normal-operation suggestion
to pull PG to VOUT. Leave PG unwired. It also indicates approximate
90% falling/93.5% rising output level (2.97/3.0855 V for 3.3 V,
below AFBR's 3.135 V minimum), not the required independent window.
Do not use PG as rail-good or optical-ready. Local automatic EN does not
prove intentional sequence shutdown; separate monitors and arm remain
mandatory. Verify actual discharge, reverse paths and all-state leakage.

## Receiver branch: benchmark damping against DC drop

The receiver branch follows the intended 1 uH filtered rail:

```text
 B3.3 -- R_damp -- L1 -- RX3.3
   |                    |
 C_B                  C_RX, bleeder, receiver and conditioner
   |                    |
 local GND ----------- local GND
```

L1 candidate [Coilcraft XAL4020-102MEC](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal40xx/xal4020-102/)
is 1 uH +/-20%, DCR 14.6 milliohm max at the published 25 C test
condition. No hot DCR guarantee is inferred; propose a separate 25
milliohm hot acceptance limit and 25 milliohm trace/path allowance.
A low-DCR inductor alone does not damp an LC resonance. A provisional
0.68 ohm series damping resistor with total +/-1% resistance tolerance
keeps a 0.6732-0.7368 ohm total path interval under these assumptions
(minimum omits other positive resistances). Require real measured or
guaranteed effective RX capacitance in a proposed 5-12 uF interval
around the nominal 10 uF plus bypass network; nominal markings alone
do not establish the interval. This choice is an intentionally
defined design envelope, not a verified BOM/lot.

AFBR-2521CZ receiver supply current max is 10 mA under the published
[receiver electrical conditions, p.11](https://docs.broadcom.com/doc/pub-005771#page=11).
Budget an *assumed maximum* 15 mA for the entire filtered branch:
10 mA receiver, up to 1.60 mA local bleeder, with the remainder for
the qualifier, conditioner, interface load and margins. Device
switching current, total current range and capacitance remain to be
verified. Do not confuse this branch current with total B load.
Worst conditional DC path drop = 15 mA * 0.7368 ohm = 11.052 mV.
The undamped natural frequency interval for the ideal L/C section is
41.94-79.58 kHz; from zeta = R/(2*sqrt(L/C)) the minimum damping
ratio is 0.687 under the proposed intervals. Real ESR, source
impedance, regulator feedback, load dynamics and bypass parasitics
change these values. The added resistor is a damping candidate,
not a guaranteed EMI/rail-transient solution.

With the same filter assumptions applied to each source:

| Conditional static quantity | LT1763 earlier | ADP7102 alternate |
|---|---:|---:|
| B3.3 minimum | 3.220000 V | 3.234000 V |
| RX3.3 after maximum DC path drop | 3.208948 V | 3.222948 V |
| Margin to worst lower supervisor recovery 3.215697 V | -6.749 mV | +7.251 mV |
| B3.3 maximum (zero path drop upper bound) | 3.380000 V | 3.333000 V |
| Margin to worst upper supervisor recovery 3.380712 V | +0.712 mV | +47.712 mV |

The prior candidate cannot guarantee recovery with this proposed
damping/branch envelope. ADP7102 leaves conditional static headroom
but 7.25 mV is still small, and must accommodate actual regulator
droop/noise and unmodeled path variation. Retain the TPS3703
separate filtered-node monitor and default-disarmed trial. A
component-selection improvement is not an architecture release.

## Conditional energy envelope of one ideal load step

Consider just a fixed ideal voltage source Vs, positive series R,L
and shunt C, initially at equilibrium at constant I_old. At time zero
load changes to constant I_new (both within 0-15 mA).
The final equilibrium has i=I_new, v=Vs-R*I_new. Set
x=v-(Vs-R*I_new), y=i-I_new. Then L*dy/dt=-R*y-x,
C*dx/dt=y and stored perturbation energy

E=(C*x^2+L*y^2)/2, dE/dt=-R*y^2 <= 0.

Initially x=R*(I_new-I_old), y=I_old-I_new. Consequently, voltage
excursion from final equilibrium is bounded for the whole ideal
response (not just sampled times):

|x(t)| <= |I_new-I_old| * sqrt(R^2+L/C).

Using the proposed interval corners, the maximum excursion is
13.272 mV. The entire envelope with ADP7102 static source bounds
is 3.209676-3.346272 V. It remains above the worst high UV
assert threshold 3.190176 V and below the worst low OV assert
threshold 3.407976 V in the *fixed-source* model. It does not remain
inside the worst recovery interval at every hypothetical instant,
and never predicts actual RESET behavior. The source regulation
loop, supply ramp, capacitor impedance beyond ideal C, repeated
steps, retained prior energy, rapid coupling and time-dependent
loads are excluded. A zero-error UART or unasserted RESET log is
not a substitute for actual rail measurement.

Reproduce the scalar corner envelope and independent numerical checks:

```sh
python -m oma.a1_receiver_filter
pytest -q tests/test_a1_receiver_filter.py
```

The tests integrate the original ideal RLC state equations at selected
load-step/damping cases and compare to the energy enclosure; they
do not prove validation of the ADP7102 regulator or real filter.
Before any schematic release, resolve actual load/capacitance and
inductor temperature bounds, characterize the regulator and filter on
a safe standalone supervised electrical fixture, then observe actual
B/RX rails, load, supervisor, OE, and independently armed LED feed
together on a common time base across all power sequences and
representative load patterns. The physical/release gates remain open.

## Separate bounded repeated-load enclosure

The single-step energy control above does not carry over to a train
of load transitions without rechecking stored energy. A tighter
independent LTI enclosure is possible when the source really is
fixed, R/L/C are constant, and the external branch current history
stays between 0 and Imax. Require initially settled load (equivalent
to a constant history before the first step) or a bounded prior
history with no extra homogeneous response from stored energy.
It does not cover power-up into an uncharged capacitor or an
independently energized node.

For the same ideal circuit, the load-to-voltage drop transfer
impedance is Z(s) = (Ls+R)/(LCs^2+RCs+1), obtained by eliminating
the inductor current from L di/dt = Vs-Ri-v and C dv/dt = i-Iload.
With a constant ideal source, the receiver voltage is Vs minus
the convolution of Iload with the causal impulse response h
of Z. For the general LTI convolution and integrability basis,
see [MIT OpenCourseWare, Oppenheim, Lecture 5](https://ocw.mit.edu/courses/res-6-007-signals-and-systems-spring-2011/431b597316940ea786c72a16b8cd6371_MITRES_6_007S11_lec05.pdf)
(pp. 2-3); the component-specific derivation below is separate.

The total signed impulse area is the DC gain R. Denote the
magnitude of its negative area by N. The positive area is then
R+N, and for all permitted current histories the convolution
lies in [-Imax*N, Imax*(R+N)]. This gives a direct voltage
enclosure without guessing the rise time, number of pulses,
or assuming a previous transition has settled:

    Vs_min - Imax*(R_max + N_max) <= v <= Vs_max + Imax*N_max

For a fixed RLC set, define Z0=sqrt(L/C), zeta=R/(2*Z0),
u=t/sqrt(LC). If zeta<1, put b=sqrt(1-zeta^2) and
theta=pi-acos(zeta). The impulse-area density in u is

    Z0*exp(-zeta*u)*(cos(b*u) + (zeta/b)*sin(b*u)).

Its first zero occurs at theta/b. Integrating the density from
that zero to infinity gives -Z0*exp(-zeta*theta/b).
The next zero's tail is positive with a factor
q=exp(-zeta*pi/b); hence the first negative lobe has
magnitude Z0*exp(-zeta*theta/b)*(1+q).
Successive negative lobes are smaller by q^2, giving

    N = Z0*exp(-zeta*theta/b)/(1-exp(-zeta*pi/b)).

At critical damping the density is Z0*exp(-u)*(1+u), and for
overdamping the corresponding decaying cosh/sinh form is
nonnegative, so N=0 for zeta>=1. The underdamped expression
tends continuously to zero. For zeta<1, zeta/b and theta
increase with zeta, so the numerator decreases and the
denominator increases. N scales with Z0 at fixed zeta.
Increasing R decreases N; increasing L/C increases Z0
and decreases zeta, increasing N. Thus the negative area
maximum on the proposed box is at R_min, L_max, C_min.
Using it together with R_max conservatively encloses the whole
box even though those two maxima need not coincide.

| Conditional metric | Value |
|---|---:|
| Minimum damping ratio | 0.687082 |
| Maximum negative impulse area | 0.057118397 ohm |
| Allowance for repeated load at Imax=15 mA | 0.856776 mV |
| Ideal repeated-load enclosure, LT1763 source | 3.208091-3.380857 V |
| Ideal repeated-load enclosure, ADP7102 source | 3.222091-3.333857 V |
| ADP7102 enclosure margin, worst lower recovery threshold | 6.394 mV |
| ADP7102 enclosure margin, worst upper recovery threshold | 46.855 mV |

At the fixed R_min/L_max/C_min corner, independent midpoint
quadrature separates positive area ~0.7303184 ohm and negative
area ~0.0571184 ohm, difference ~0.6732 ohm. In the numerical
original-state sanity check, choose the full load on those
historical intervals where h at the target observation is
positive (for minimum voltage) or negative (for maximum
voltage). This adversarial *synthetic* load history reaches
approximately 3.223045224 and 3.234856776 V, respectively,
from a 3.234 V fixed source; it tests the enclosure rather than
asserting an actual receiver current waveform. The whole-box
lower limit is smaller because it combines independent extrema.
Checks also cover nonnegative critical/overdamped impulse
response, near-critical continuity, both DC loads, and the
monotonic corner selection.

Reproduce this separate control without hardware:

```sh
python -m oma.a1_receiver_repeated_load
pytest -q tests/test_a1_receiver_repeated_load.py
```

The candidate conclusion is narrowly useful: *bounded repeated
receiver load alone*, for the ideal fixed-source and constant
component box, cannot consume the proposed recovery margin.
The remaining 6.394 mV is not an allocated allowance for real
source ripple or regulator stability: those change the model.
Prioritize calibrated B3.3 and RX3.3 voltage and receiver current
on a common time base, measured effective filter values,
regulator loop/load interaction and all power/initial charge
sequences. Coupled LED loading of the source, unidentified
parasitics and actual receiver readiness remain open. This
does not establish continuous physical valid rail or any
fabrication, release, or physical service claim.

### Conditional bounded source waveform

The static regulator interval is across allowed fixed reference
voltages, not a measured time-dependent ripple amplitude.
For a fixed reference V0 in that interval, let Vs(t)=V0+dVs(t),
where the actual source history satisfies |dVs(t)|<=d. Keep the
same constant passive RLC section and bounded receiver current
history as above. Superposition gives the independent source
transfer H(s)=1/(LC*s^2+RC*s+1). This is an external-input
enclosure, not a regulator/control-loop model.

In normalized time u=t/sqrt(LC), the source impulse density is

    h(u) = exp(-zeta*u)*sin(b*u)/b, b=sqrt(1-zeta^2)

for 0<zeta<1. Successive signed half-lobe magnitudes decrease
by q=exp(-zeta*pi/b). The total signed area is unity (DC gain);
the first positive lobe therefore has area 1+q, and the sum of
negative lobe magnitudes is q/(1-q). The absolute integral is

    G = 1+2*q/(1-q).

At critical damping h=u*exp(-u); for overdamping the difference
of two decaying exponentials is nonnegative, so G=1.
The underdamped case tends continuously to unity as zeta approaches
one. G decreases as zeta increases, so its maximum over the
proposed independent component box occurs at R_min,L_max,C_min:
1.108063011. The output contribution of the source disturbance
is bounded in magnitude by G*d (convolution with a bounded
input). The prior repeated-load interval can therefore expand
by this amount on each side, even if source and load vary
simultaneously. Additional homogeneous energy from startup or
inconsistent initial charge is not included.

| Assumed absolute source deviation | Ideal ADP7102 receiver interval | Inside static recovery band? |
|---|---|---|
| 0 mV | 3.222091-3.333857 V | Yes |
| 5 mV | 3.216551-3.339397 V | Yes |
| 6 mV | 3.215443-3.340505 V | Not established |

The lower recovery margin divided by G is 5.770264 mV,
the limiting conservative ceiling on d for strict containment.
It is not a guaranteed allowable physical ripple specification:
5 mV leaves only about 0.854 mV of ideal lower margin; a 6 mV
bound failing containment does not establish a physical trip.
The older LT1763 case is not contained even at zero deviation.

Independent midpoint quadrature verifies signed and absolute
areas across underdamped, critical and overdamped cases.
An original-state RK4 control uses the distinct source and load
kernel zero crossings as historical switching boundaries and
attains both fixed-corner ideal extrema with sign-selected,
synthetic source and load inputs. Reproduce:

```sh
python -m oma.a1_source_waveform
pytest -q tests/test_a1_source_waveform.py
```

Before a physical acceptance decision, establish the actual B3.3
reference for the unit and conditions, including drift, and
bound its deviation with calibrated common-timebase measurements,
bandwidth/coverage and uncertainty. Separately measure RX3.3,
receiver current and effective passive parameters, qualify the
regulator's load interaction and startup, and retain reset/arm
and optical metrology gates. No bound on unseen excursions,
actual measured ripple, stability, fabrication readiness, or
receiver operation is established here.
