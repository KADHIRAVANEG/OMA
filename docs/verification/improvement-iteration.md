# Continued engineering improvements

Copyright © 2026 Kadhiravan EG. All Rights Reserved.

## Hardware evidence audit

Run `python tools/audit_traceability.py`. The audit checks file references in the
requirements matrix and lists rows whose actual evidence is unavailable.
It also checks that each requirement ID in the separate hardware requirements
table and each of the five declared verification gates occurs exactly once;
missing, malformed, duplicate or ambiguous rows cannot certify reference
integrity. Current result: 23 rows (18 requirements and five verification
gates), no missing reference files, 11 rows with unavailable evidence.
Existing files do not establish that acceptance criteria passed. This
command grants no fabrication or physical-validation status.

## Reproducibility and analytical checks

`tests/test_blueprints.py` compares generated top/isometric SVGs with committed
artifacts, parses the XML, and rejects script elements and external href assets.
`tests/test_engineering.py` independently verifies prototype UART serialization
and ideal payload throughput from 74 wire bytes, 64 payload bytes, 8N1 framing,
and 250 kbaud. This is a calculation, not measured throughput.

## Website reliability

Failed blueprint image requests now show recovery guidance and a Retry drawing
control. Sheet switching clears the failure state. A browser test aborts the
request, restores connectivity, and verifies recovery without leaving Blueprint.

## Remaining engineering work

Optical power-window closure, Pi electrical bridge design, supplier and footprint
review, and physical bring-up remain open. Draft PRs #7 and #11 have separate
firmware/model work; this iteration does not merge them or duplicate those changes.

The UI polish adds an Overview shortcut to Blueprint and stable hover geometry
for review actions. Recovery panels use the graphite interface palette and fit
inside a phone viewport. Sheet changes reset drawing panning so the next sheet
starts in view. Browser coverage includes aborted image requests, successful
retry, mobile recovery bounds and scroll reset.
