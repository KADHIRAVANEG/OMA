# Next research milestones

1. **Calibration and evidence:** verify primary references, choose a conventional
   channel and an accessible optical transceiver pair, record measurement conditions
   and uncertainty. Preserve hypothetical examples as separate experiments.
2. **Controlled link experiment:** maintainer-reviewed apparatus; measure loss,
   BER, converter delay and total input power at matched traffic and temperature.
   Record test scripts, equipment calibration and raw data before performance claims.
3. **Model refinement:** validate against measurements; add burst faults, bounded
   retries, FEC, thermal tuning, heterogeneous graph resources and queue scheduling.
4. **Physical routing study:** approved nonconfidential stack candidates, actual
   bend/crossing/coupling limits, mechanical envelopes and tolerance analysis.
5. **Endpoint integration:** establish a timing/ordering contract and a legal route
   to controller access before investigating a protocol-specific PAL prototype.

The interactive 3D model supports architecture review; it is not an intermediate
manufacturing file. Novel implementation details require private maintainer review
before any public disclosure or release. No deployment or publication is automated.

## Completed software milestone

The initial research foundation and interactive architecture workbench are
implemented. The package includes validated electrical/optical analytical models,
energy and reliability accounting, five graph topology forms, six scenarios,
comparison exports and plots. The local 3D viewer includes six focused sections,
component inspection, layered geometry, route animations, simulation imports,
camera framing and local PNG/GLB/configuration exports. Automated checks cover
these behaviors; see [verification evidence](testing-report.md).

This completes the initial software milestone only. Calibration, measured hardware
validation and detailed physical integration remain the research milestones above.
