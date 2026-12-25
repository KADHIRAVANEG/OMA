# Equal pre-FEC bit error fractions need not imply equal service

Forward error correction (FEC) is part of an active physical-layer profile,
not a fixed penalty that can be transferred from an optical to an electrical
implementation. The [electrical profile review](electrical-link-profile-evidence.md)
and [receiver window](optical-receiver-window.md) distinguish reported
sensitivity, raw error criteria and decoder/service boundaries.

An [IEEE P802.3by task-force contribution, 4 February 2015, slide 9](https://www.ieee802.org/3/by/public/adhoc/architecture/ran_020415_25GE_adhoc.pdf#page=9)
describes the Clause 91 RS(528,514) example: one codeword has 528 ten-bit
symbols, with 514 information symbols and a seven-symbol error correction
radius. The contribution examines independent and burst-error assumptions.
A [later P802.3df contribution, 18 May 2022, slides 3-4](https://www.ieee802.org/3/df/public/22_05/22_0518/ran_3df_01a_220518.pdf#page=4)
discusses how equalizer error propagation and lane multiplexing change
which FEC symbols a burst affects. These are primary engineering
contributions, not a claim to implement or certify an IEEE PHY.

For a bounded error-only code with this declared correction radius,
an incorrect symbol is a symbol containing at least one wrong bit.
A word with at most seven such symbols is within the mathematical
correction guarantee of the corresponding valid code; a word with
more is outside that guarantee. This alone neither executes a decoder
nor determines its detected/undetected errors.

## Exact counterexample at a common denominator

Use eight invented complete logical codewords, 42,240 raw code bits.
The following are three distinct synthetic error masks, each with eight
incorrect bits (same error fraction 1/5280, about 1.894e-4).
All offsets are zero-based **logical codeword bits after mapping and
deinterleaving**, not inferred physical lane/serial offsets.

| Wrong-bit locations | Wrong symbols | Nonzero words within radius | Words beyond radius | Clean words |
| --- | ---: | ---: | ---: | ---: |
| 0,1,...,7 in a single symbol | 1 | 1 | 0 | 7 |
| 0,10,...,70 in one word | 8 | 0 | 1 | 7 |
| 0,5280,...,36960, one in each word | 8 | 8 | 0 | 0 |

Thus identical observed pre-decoder bit-error fractions can imply different
error-only correction guarantees. Identical total symbol errors can also
be distributed differently across words. Real FEC, errors beyond radius,
decoder status, frame mapping and error correlation must be recorded
separately. In this example 514/528 is only codeword information fraction
before other overhead, not application payload goodput.

The helper `oma.fec_error_exposure.screen_known_errors` counts unique
incorrect bit positions in a complete declared logical mask, and affected
symbols per codeword. Zero or omitted positions are interpreted only within
the explicit complete-mask assumption. It rejects ambiguous duplicate or
out-of-range offsets. A word beyond radius is not labeled an observed
uncorrectable decoder result; the helper cannot distinguish rejection,
miscorrection or a successful special case outside the guarantee. It is
not a FEC codec, lane map, probability model, timing model or PHY test.

Replay the controls using:

```sh
pytest -q tests/test_fec_error_exposure.py
```

## Evidence for the future high-speed paired experiment

Freeze actual coding, interleaving and lane-to-codeword mapping, bit/symbol/word
counter definitions and raw-rate denominator. Preserve reported corrected
and uncorrected codeword counters, exact counter reset/overflow rules and
whether they are before/after the applicable decoder. Determine actual
complete payload delivery and rejected/missing records over the same energy
window. A raw BER claim alone is insufficient for matching the two media
or deciding an energy advantage. No optics, electrical link, FEC hardware
or physical test has been executed for this synthetic control. The original
frozen 20-case model remains unchanged.
