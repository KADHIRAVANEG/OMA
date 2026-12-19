# Meter acquisition apertures in the Gigabit pilot

**Offline method and invented example only. No meter or link was measured.**

A host poll timestamp, an instrument data-update interval and the actual acquisition
span are three different things. The [WT310E user manual, measurement-period
description](https://cdn.tmi.yokogawa.com/1/6196/files/IMWT310E-01EN.pdf#page=17)
describes how in normal measurement the synchronization waveform can shorten
the acquisition period to the first and last same-slope crossings. It also
specifies a whole-update fallback in some cases. Neither statement identifies
the actual acquisition span for an arbitrary row. Averaged, stale, peak or
integration readings require their own acquisition and validity evidence.

## Evidence required

- Supply verified half-open apertures in one known clock epoch, aligned to the
  accepted traffic window. Do not treat a timestamp with unbounded latency as an
  aperture endpoint. The scope must bind the trial, meter, channel, measurement
  mode and clock; an identical scope string is a check, not proof of provenance.
- Each observation needs full-aperture energy bounds. A documented average of
  active power over that exact aperture may be converted with its full duration,
  carrying uncertainty. A single point sample or moving average is not enough.
- The signed power envelope must bound energy divided by duration for each
  retained and omitted piece. Do not set the lower bound to zero merely because
  the device draws net AC energy over long windows. A separately supported
  envelope is needed for time not covered by any aperture.
- Overlapping or duplicate source apertures are rejected, not added. Unknown
  gap energy leaves the full-window result unknown. If all time is uncovered,
  any reported interval is envelope-only, not a meter measurement. No inference
  about the medium is valid without independent service and comparison checks.

## Bounds

Let the full aperture last T microseconds, the overlap last t, and the full
energy lie in [L,H] picojoules. Let the signed power bounds be [a,b] microwatts.
The retained part alone permits [a*t,b*t]; subtracting any allowed omitted
energy further constrains it to [L-b*(T-t),H-a*(T-t)]. Intersect the two
intervals. An empty intersection rejects the inputs. This does not assume
power is constant, and it does not time-scale the observed energy. Sum the
retained bounds from disjoint apertures and, only if independently bounded,
the gap contributions. Divide by the full accepted duration for average power.

## Reproduce the invented case

From the repository root:

```sh
PYTHONPATH=src python -m oma.meter_aperture_io docs/research/fixtures/meter-aperture-synthetic.json
```

An invented 100 ms update from 1 to 101 ms has a witnessed 80 ms aperture
(20–100 ms); the two uncovered tails total 20 ms. A 6 W aperture average gives
0.48 J in the measured portion. With an invented gap envelope of 0–10 W
the accepted-window energy is 0.48–0.68 J, or 4.8–6.8 W. A hypothetical
6.2 W comparator cannot be ordered safely on this evidence, even before its
own uncertainty is added. Neither the example timings nor power are meter
specifications. Changing the gap envelope to null withholds the full-window
result. No comparison is made to or used to calibrate the 32 Gb/s model.
