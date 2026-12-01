# S05 QA — ev-incentives (2026-12-01)

Run `python test_ev_incentives.py --report`; machine result: [S05_QA_REPORT.json](S05_QA_REPORT.json).

| Area | Check | Result |
| --- | --- | --- |
| Provenance | The 116 files of the four 2026-12-01 manifests match SHA-256 and size | Pass |
| Duplicates | Natural keys of events, terms, funding | Pass |
| Source agreement | Every amount and cap appears in its own decree (presence check, not position) | Pass |
| Source agreement | The 2021, 2024 and 2026 commercial-vehicle tables match a table-mode extraction cell by cell, in order | Pass |
| Arithmetic | DPCM August 2022 ceilings total 650 million; the 2021 split totals the 420 million refinancing | Pass |
| Arithmetic | DL 104/2020 split totals 300 million; 2021 splits total 350 and 100 million | Pass |
| Cross-document | 650 - 40 + 20 reproduces the 630 million announced for 2023 | Pass |
| Versions | Every replacement date has an effective act; replaced and replacing wordings do not overlap | Pass |
| Arithmetic | 2022-2024 ceilings 650 million per year; 2024 reallocation 310; reserve 20; shares 100% | Pass |
| Cross-document | 3.20% of 312,264,475.31 equals the 9,992,463.21 of the 3 June 2024 directorial decree | Pass |
| Cross-document | (6,000 + 5,000) x 1.25 = 13,750, a figure also in the ministry release | Pass |
| Dates | Effective dates need a citing document; proven publication beats the list date | Pass |
| Dates | Gazette publication dates equal the issue date in the acquired Gazette URL | Pass |
| Scope | Certified-row list rebuilds and excludes flagged rows | Pass |
| Coverage | Every legal act linked by the 29 November landing page is represented | Pass |
| Gaps and consistency | See [DISCREPANCIES.md](../DISCREPANCIES.md) | Open: EVI-003, 005, 011, 013, 014, 015 |

**Limit:** outside the three tables, the automatic check proves that a number occurs in the decree, not that it is attached to the right beneficiary or condition. Those links rest on reading by the AI agent; no independent human review has been done. Outlier statistics do not apply to legal amounts.
