# Category 5 — S02 addendum for `policy-timeline` (2026-12-04)

[Category](README.md) · [S01/S02 category assessment (2026-12-03)](S02_CATEGORY_ASSESSMENT_20261203.md) · [policy-timeline](policy-timeline/README.md)

This file adds one decision to the 2026-12-03 assessment. It does not change that file, and decisions D1-D6 there stay as recorded.

## Context

- S05 and S06 built the candidate list from four fixed Normattiva title searches. A candidate needed a fuel or excise term in its title.
- The S08 analytical check D2 found 30 months where the certified MASE monthly excise component changes and no policy-timeline act is published or in force within one month.
- The offline review classified 14 of them as likely missing acts. Its output is [`policy-timeline/processed/s08_mase_excise_gap_review.csv`](policy-timeline/processed/s08_mase_excise_gap_review.csv), recorded in [PT-012](policy-timeline/DISCREPANCIES.md).
- Most of those leads are budget laws and omnibus decree-laws whose titles name no fuel term, so the title searches could not admit them.

## Decision recorded

- **D7 — settled 2026-12-04 by the project owner.** For `policy-timeline`, acts outside the four fixed title searches are admitted as candidates when a MASE excise change points to them. That means the act is named as a lead for a month in `s08_mase_excise_gap_review.csv`.
  - Admission does not make an act an event. Each article must still pass the D4 scope test on its own text: a fuel AND an excise term, or an average-price display duty, read without Normattiva's editorial notes.
  - The method is unchanged: Normattiva Open Data only, exact type/number/year lookups, a new snapshot, and 1 s spacing.
  - The run stops at the first blocked answer. D6 still applies: no Gazzetta Ufficiale, no ADM.
  - A lead stays a hypothesis until its text is acquired and screened.
