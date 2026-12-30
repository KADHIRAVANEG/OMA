# M0/M1 local engineering verification

Copyright © 2026 Kadhiravan EG. All Rights Reserved.

This is evidence for a **review candidate**, not a completed or validated optical
motherboard. M0 is Ready for review. M1 is Designed with checked sub-artifacts;
optical window and independent hardware reviews remain blocking. M2 mechanical
artifacts are review envelopes. M3 has no physical evidence.

| Check | Evidence | Result |
|---|---|---|
| KiCad 10.0.8 ERC | erc.json | 0 reported errors / warnings; see configured checks |
| KiCad 10.0.8 routed PCB, refilled planes | drc.json | 0 violations; 0 unconnected items |
| Schematic/PCB parity | drc.json + prototype.net.xml | 0 parity issues; signal nets cross-checked against design.json |
| C host protocol, GCC ASan/UBSan | firmware-host-test.txt | December 24 host controls: CRC, PRBS, 10000 clean frames, byte-erasure recovery, stale/reordered sequence and pause/reset controls; ASan/UBSan (local leak detection disabled) and separate UBSan pass |
| AVR GCC 7.3.0 ATmega2560 build | firmware-build.txt | December 24 ELF/HEX built; 5610 program bytes, 472 static data bytes; stack excluded |
| Icarus Verilog 13.0 | rtl simulation report | 1000 bits / two injected errors; gating, reset and saturation pass |
| OpenCascade OCP 7.8.1.1 | mechanical.json | 20 valid solids; no component-body intersections |
| STEP import readback | step-readback.txt | Assembled/exploded models each retain 20 valid solids |
| Python numerical/artifact suite | pytest | 41 pass; strict mypy covers 8 simulator source files |
| Ruff lint and formatting | source checks | Pass; long KiCad/SVG serialization lines have documented style-only exemptions |
| Reference optical window | prototype-budget.json | **FAIL to close**: overload margin −1.4 dB, before 1-dB reserve |

Tools were absent initially. System sudo required a password, so isolated
compatible Arch tool packages and the official Arduino AVR compiler were extracted
into a user-local cache, and OCP was installed in a separate Python 3.12 environment.
No tool binaries/libraries are included in the repository. Set `KICAD_STOCK_DATA_HOME`
to the extracted share/kicad path when using that isolated KiCad installation;
otherwise its API schema path logs an installation diagnostic. Setting the resource
path resolves that diagnostic. The recorded reports include error and warning severities and list
checks ignored by their configured rule sets. Zero reported findings is not
evidence that all possible design rules were enabled. Normal image-
handler debug messages from the isolated tool do not describe circuit violations.

An initial DRC caught courtyard overlap and via clearance faults; those were
corrected geometrically. Adding power fill exposed an isolated thermal island;
the +5-V zone now uses solid pad connections, requiring solder heat review.
Parity checking exposed auto-generated no-connect net naming; isolated singleton
nets were aligned with the schematic, without electrically tying retaining pins.
The final reports are after these corrections.

Reproduce on a workstation with KiCad 10, Icarus, AVR GCC, Python package and OCP:
`tools/check_hardware.sh`. Set `OMA_CAD_PYTHON` to the isolated CAD interpreter
when it differs from the main Python environment. The runner also exports/reads
CAD and records input hashes after successful checks. See native file and firmware
READMEs for details. The new hardware CI workflow covers portable C/AVR/HDL/Python
and CAD checks; its hosted status is tracked separately from the local evidence below.
KiCad native checks are local and must be rerun after every design edit.

### Shared portable replay (December 31)

The local runner and hosted hardware workflow now call the same two
entry points for the independent replay checks:

- `tools/check_portable_digital.sh`: native UBSan octet-insertion witness,
  aligned FPGA loopback and independent PRBS phase/valid-gating witness.
  A relocated Icarus install may use `OMA_IVERILOG_LIBDIR` for both
  compiler and runtime module paths. Each invocation has a private
  temporary build directory.
- `tools/check_cad_replay.sh`: verify the checked-in STEP and GLB geometry
  before regenerating, then verify fresh STEP shape signatures, geometric
  negative controls and binary GLB position bounds. Use
  `OMA_CAD_PYTHON` for the pinned OCP environment.

Run the CAD replay in a disposable checkout when the intention is to
audit rather than refresh artifacts; it rewrites generated CAD files.
Neither helper reports a physical verdict. The full local runner still
adds KiCad, firmware, analytical evidence and Python tests, and updates
recorded reports/board files as documented. A failed shared check now
prevents the local runner or hosted job from reporting tool completion.


Outstanding: exact fitted-part/vendor review, optical power/current closure, loaded
rail/logic margin, solder/thermal/connector process review, fabricator rules and
cost/availability quotes. Physical acceptance and all actual measurements remain
pending. No Gerbers, drill or assembly-position release files were generated.

## Independent verdicts

| Scope | Verdict | Interpretation |
|---|---|---|
| Tool execution | Recorded reports available | Historical native and software reports exist; runner completion and hosted CI are separate. |
| Design-rule checks | PASS | Zero recorded ERC, DRC, unconnected and schematic-parity findings under the recorded configuration. |
| Requirement closure | BLOCKED | A-05 analytical optical window FAIL: overload margin -1.4 dB, or -2.4 dB after the 1-dB reserve. Other laboratory and independent review gates remain open. |
| Physical hardware validation | NOT AVAILABLE | No fabricated, assembled or measured prototype evidence. |
| Fabrication release | NOT RELEASED | Independent sign-offs and approved process required. |

The machine-readable [artifact-evidence.json](artifact-evidence.json) records
these distinctions and the SHA-256 digests of the underlying reports and design
inputs. It is not an overall hardware pass. To verify its consistency without
running native tools, use `python tools/record_hardware_evidence.py --verify`.
A successful software runner establishes only that its scheduled commands
completed; it does not override the optical requirement failure or authorize
fabrication. This reporting revision summarizes existing reports without
rerunning the native tools or rebinding changed design inputs.
The verifier also independently replays the A0 reference optical-window
fields from the registered design assumptions using exact decimal rational
arithmetic. A claimed pass inconsistent with its numerical reserves or
loss interval is rejected, even when the report is newly summarized.
This is an analytical consistency check, not an optical measurement.

## December 25 offline replay

See the [Target A offline verification checkpoint](target-a-offline-closeout.md)
for fresh KiCad, host, AVR and analytical replay results and requirement-by-requirement
disposition. The earlier table above describes historical evidence; the checkpoint
does not promote any requirement to physical acceptance.

## Typography-only refresh (24 December 2026)

The title-block and silkscreen label separators were changed from U+2014 to
ASCII hyphens. KiCad 10.0.8 was rerun against the edited native files:
ERC, DRC, unconnected items and schematic parity each reported zero issues.
The new native reports differ from the prior recorded reports only in their
actual run dates. DRC was run against the existing saved board and zone fill,
without rewriting the board. The schematic SVG was regenerated from the
edited schematic; its changed strokes are confined to the two affected title
block labels. No electrical definitions, PCB routing, mechanical geometry,
firmware or HDL changed. The CAD generator changes only the text in the
top-view SVG. Input hashes now bind the typography-only revision; all earlier
firmware, HDL and mechanical evidence remains the previously recorded
evidence, not a fresh run. Hardware validation remains unavailable.

## Target A firmware recovery refresh (24 December 2026)

The original wire format is unchanged. A reproducible deletion of byte 15 in
frame 1 previously caused the subsequent intact frame to be missed. The new
parser retains an eligible header suffix after a rejected candidate. A separate
CRC-valid but mismatched candidate case (sequence 125, erased offset 30) recovers
the following frame; its 168 mismatched positions are not physical bit errors.
Host controls and the AVR cross-compile were rerun, and the firmware test/build
report digests and test source are bound in the summary. KiCad and mechanical
reports are unchanged, and none of this proves operation on actual hardware.
No firmware has been flashed.

Subsequent December 24 host control fixed the stale-sequence counter defect: a late
0 after 0,1 no longer advances the cursor backwards, adds goodput or fabricates a
gap upon receipt of 2. The source/test/build reports were refreshed together.

The same refresh includes host tests that finish a frame before acknowledging a
pause and require a fresh transmit-complete observation before admitting local
receive reset. AVR binary was rebuilt. The two-endpoint synchronized measurement
procedure remains unverified, and local diagnostics cannot replace a peer witness.

### Native report scope integrity

The historical summary previously accepted a synthetic DRC report restricted
to warnings and a contradictory repetition of the violations field whose
last value was empty. Neither should be interpreted as a clean report for
the declared error-and-warning check. The reader now rejects duplicate JSON
fields (including nested findings and the saved manifest), nonstandard
nonfinite constants, wrong
native report schema/source and severity lists missing either errors or
warnings. This is a validation of the recorded report format and declared
scope only; ignored-check settings and report provenance still require
review. The original report files and saved evidence record are unchanged.
See `tests/test_hardware_artifacts.py` for the temporary-copy negative
controls. No new native-tool or physical results are asserted.
