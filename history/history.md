# OMA research history

This is the chronological research record for Optical Motherboard Architecture.
Dates and times use India Standard Time (UTC+05:30). A completed documentary
or software milestone is not a claim of validated hardware. The authoritative
technical details remain in their linked specifications, evidence reports and
pull requests. The [development roadmap](../docs/roadmap.md) describes planned
work; this history records work actually completed.

## Baseline - 26 December 2026, 10:06 IST

The snapshot immediately before the history folder was created is main commit
[1786103](https://github.com/KADHIRAVANEG/OMA/commit/1786103bba0b9c4617cdd739c1affc4ec0377607).
At this cutoff, the research study has completed Phase 2 and Phase 3 is in
offline experimental preparation. Phase 4 and Phase 5 remain research concepts.
The following timeline is the initial evidence-backed index; the comprehensive
chronology will be expanded at the 27 December manuscript checkpoint.

| Date | Completed work | Evidence and boundary |
| --- | --- | --- |
| 8 Dec | Carrier concept and nominal mechanical fit gauge | [PR #4](https://github.com/KADHIRAVANEG/OMA/pull/4); visualization/CAD, not an assembled optical motherboard |
| 16 Dec | Research CI and reproducibility controls | [PR #11](https://github.com/KADHIRAVANEG/OMA/pull/11), [testing evidence](../docs/testing-report.md) |
| 22 Dec | Replayed all 20 hypothetical matched-link cases; prepared 13-page author-review manuscript | [Matched-link method](../docs/research/matched-link.md); no physical measurements |
| 24 Dec | Documented roadmap checkpoints, A1 interface boundaries, firmware recovery and local software-only IPv4 rehearsal | [PR #102](https://github.com/KADHIRAVANEG/OMA/pull/102), [Target A interface review](../docs/architecture/target-a-a1-interface-review.md), [Target B interface](../docs/interfaces/target-b-cm5-ethernet-stage.md) |
| 25 Dec | Repeated local IPv4 acquisitions, offline KiCad and AVR/host firmware verification | [PR #134](https://github.com/KADHIRAVANEG/OMA/pull/134), [PR #150](https://github.com/KADHIRAVANEG/OMA/pull/150), [offline closeout](../docs/verification/target-a-offline-closeout.md); optical operating window still fails |
| 26 Dec | Audited source boundaries, optics and copper qualification, statistics and mechanical seating | [PR #161](https://github.com/KADHIRAVANEG/OMA/pull/161), [PR #163](https://github.com/KADHIRAVANEG/OMA/pull/163), [PR #164](https://github.com/KADHIRAVANEG/OMA/pull/164), [PR #165](https://github.com/KADHIRAVANEG/OMA/pull/165); no real link measurements |

The 26 December baseline has 1,119 passing Python tests, both exact-head
GitHub Actions workflows passed and an unchanged 20-case model digest:

`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`

The numerically worked model is conditional on its declared 32 Gb/s per
direction input and does not establish measured OMA throughput, energy,
physical BER or motherboard interoperability. The source code and independent
replay are described in [matched-link audit](../docs/research/matched-link-audit.md).

## Manuscript and journal progress

| Date (IST) | Record | Status |
| --- | --- | --- |
| 22 Dec | 13-page manuscript and reproducible simulation supplement prepared | Private author review; not submitted |
| 24 Dec | 14-page monochrome revision with 14 tables, 5 figures and 22 references | Private author review; no formal similarity-score certification |
| 24 Dec, 12:03 | Eligibility inquiry to JAEDS editorial office | Original address returned a permanent delivery error |
| 24 Dec, 12:45 | Same eligibility inquiry resent to the publicly listed JAEDS Chief Editor, Prof. Dr. Wan Ahmad Najmi bin Wan Mohamed | No attachment; no delivery confirmation implied |
| 26 Dec, 10:12 | Targeted correspondence check | No new reply or alternate bounce; silence is not rejection |
| 26 Dec | Official IJECBE and Acta Polytechnica review templates checked; private format trials and backup inquiries prepared | No backup inquiry sent; no submission |

The eligibility inquiry asked about the current Word template, disclosed
generative-AI assistance in technical analysis, coding and drafting, separate
All Rights Reserved software/replay artifacts, and whether author charges
apply. The public [editorial team](https://jaeds.uitm.edu.my/index.php/jaeds/about/editorialTeam)
identifies the editor. No editor acceptance, article publication or DOI has
been obtained. Backup venues remain conditional on policy fit, author review,
disclosures and rights; [IJECBE policy](https://ijecbe.ui.ac.id/go/editorial-policies)
and [Acta Polytechnica policy](https://ojs.cvut.cz/ojs/index.php/ap/about)
state fee-free publication and reader access. No simultaneous submissions.

For confidentiality and double-blind review, the public history excludes
unpublished draft text or distinctive unpublished title, raw correspondence,
mailbox addresses, private artifact links and personal author-review materials.
This does not change licensing or authorize release of unpublished material.

## Open research gates

- Perform physical Target A rail, optical-window, link and firmware tests
  only after a qualified circuit and supervised equipment are available.
- Establish same-medium Gigabit repeatability before comparing the two
  implementations under matched measured service and aggregate switch energy.
- Verify actual CM5 carrier fit and optical integration; CAD and printable
  fit gauges alone do not constitute board manufacturing data.
- Complete author review, venue-specific disclosure, rights and originality
  checks before any eligible journal submission.

Future research-history entries belong in this folder. For a complete
commit-level audit use the [merged pull request index](https://github.com/KADHIRAVANEG/OMA/pulls?q=is%3Apr+is%3Amerged)
and [Actions](https://github.com/KADHIRAVANEG/OMA/actions). Link evidence instead
of duplicating the underlying technical documentation. Keep each date's actual
verified state and record any later corrections explicitly.
