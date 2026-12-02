# S06 — Normalization notes (ev-tax-benefits)

Producer: `python -I normalize_ev_tax_benefits.py`. It needs `pdftotext` on PATH. It reads both manifests (`20261202T142812Z`, `20261202T151342Z`).

Outputs (`ev-tax-benefits-S09-v2`):

| File | Rows | SHA-256 (2026-12-02) |
| --- | ---: | --- |
| `policy_benefits.csv` | 22 | `0a413818364f6c9979f13e0313e4f7e7e10b3edb75bbd179ef7d03157264df03` |
| `policy_events.csv` | 12 | `dc296b6a5a9266e54ce379b9bacf40cf3de5f1082d875839cb59df5ad66e3c81` |
| `../load_ev_tax_benefits_sqlserver.sql` | — | `838e668b072199ebc878a7a0fed60a28f5f3ebf401c7dd862622614aed79f5a3` |

The v1 hashes for 15 + 7 rows were `913af284…`, `74a6009e…` and `2d7855d4…`. The v1 outputs are superseded, not edited in place: the files are regenerated from the same raw folders plus the new one.

## Rules

**Text:**
- Text is cut verbatim between fixed anchors. A missing or repeated anchor stops the build.
- `[...]` joins a lead-in and the letter or comma it governs.
- Piemonte letter g ends at the start of the next letter (`; [n] g bis) ` or `; h) `), not at its internal reference to letter g bis (DISC-EVT-006).

**Dates:**
- Dates are ISO `YYYY-MM-DD`, converted from:
  - `d-m-yyyy` (Normattiva);
  - `dd/mm/yyyy` (Arianna timeline);
  - `yyyymmdd` (BOE);
  - Italian month names (titles, Valle d'Aosta B.U.);
  - `dd.mm.yyyy` (German Stand).
- Legal validity, enactment, gazette publication and retrieval stay in separate columns.
- **Piemonte history:** consecutive Arianna versions whose letter g is identical (ignoring note markers `[n]`) form one row. Arianna versions are versions of the whole law, and most of them do not touch letter g. This differs from Normattiva, where each version is an article version and is kept as its own row.
- **Validity of each Piemonte row:**
  - The interval is printed by the Arianna timeline (`ARIANNA_VERSION_INTERVAL`).
  - The interval starting 2016-04-01 is carried by the gazette row. Its end, 2017-11-22, comes from the timeline, flagged `END_FROM_ARIANNA_TIMELINE`.
  - That row's `retrieved_at_utc` is the later of the two snapshots.
- **Validity of the Valle d'Aosta rows:**
  - **l.r. 16/2019:** valid from 2019-10-23. This applies the act's own rule ("entra in vigore il giorno successivo a quello della sua pubblicazione") to the printed B.U. date 22 October 2019 (`STATED_ENTRY_INTO_FORCE_RULE`, migration 060).
  - **End of l.r. 16/2019:** 2023-12-31, from the repeal in l.r. 28/2023 art. 13 c. 3, which takes effect from 2024-01-01.
  - **l.r. 28/2023:** valid from 2024-01-01 as stated.

**Original units:**
- Shares are kept as written: "ridotto ad un quarto" → `payable_share` 0.25; an exemption → 0.
- Valle d'Aosta "per ulteriori tre anni" → `duration_years` 3 with `duration_start_basis` `AFTER_NATIONAL_EXEMPTION`. It is not converted to a total of 8.
- Spain's ceiling stays a percentage (75).

**Codes:**
- `jurisdiction_code` uses ISO 3166: `IT`, `IT-21`, `IT-23`, `IT-TN`, `DE`, `ES`.
- `powertrain` is `electric`, `electric_retrofit` or `not_specified`.

**No correction:**
- `corrections.json` is empty.
- Unverified values are NULL, with a `quality_flag` that names the DISCREPANCIES issue.
- DISC-EVT-003 and DISC-EVT-004 were filled from new primary evidence. These are not corrections of a source value.
