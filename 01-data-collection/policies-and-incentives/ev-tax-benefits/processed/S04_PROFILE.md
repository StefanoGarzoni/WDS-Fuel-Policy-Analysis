# S04 — Profile and schema design (ev-tax-benefits)

Snapshot `raw/20261202T142812Z/` (manifest `raw/SNAPSHOT_MANIFEST_20261202T142812Z.csv`): 32 files, 833,133 bytes, SHA-256 and retrieval time per file; 3 documented access blocks.

## What the files contain

| Kind | Files | Real structure found |
| --- | --- | --- |
| Normattiva act pages | 2 (HTML) | Title, `(GU n.… del dd-mm-yyyy …)`, `showArticle(...)` links with `art.versione` per article |
| Normattiva article versions | 9 (HTML) | Article text and `Testo in vigore dal: d-m-yyyy [al: d-m-yyyy]`; amendments marked `((…))` |
| Normattiva amendment notes | 9 (HTML) | "La LEGGE … n. … (in G.U. dd/mm/yyyy …) ha disposto … la modifica dell'art. …" |
| Piemonte gazette | 1 (PDF, text layer, typographic quotes) | Header `REGIONE PIEMONTE BU52S1 31/12/2015`, articles, then the coordinated text of the amended art. 5 |
| Arianna | 1 (HTML, UTF-8) | Current consolidated l.r. 23/2003 with numbered amendment notes |
| gesetze-im-internet | 1 XML zip + 1 HTML | `<standangabe>` ("zuletzt geändert durch Art. 1 G v. 22.12.2025 I Nr. 342"), `§ 3d` with Abs. 1–4 |
| BOE API | 1 (XML) | `<version id_norma fecha_publicacion fecha_vigencia>` per consolidated version of art. 95 (one version) |
| Terms / robots | 7 | Reuse notices and robots rules (see S02) |

## Logical design

- **`wds.policy_benefits`** (new, migration [058](../../../database/schema/058_policy_benefits.sql)): one row per provision text version. Natural key `(source_id, jurisdiction_code, act_code, provision, text_version_label, powertrain)`; physical PK adds the snapshot SHA. Values: `payable_share` (share of ordinary tax still due), `max_reduction_pct` (ceiling of an optional reduction), duration, eligibility window and cap, legal validity (`valid_from/valid_to` + `validity_basis`), `text_original`, `quality_flag`, `retrieved_at_utc`.
- **`wds.policy_events`** (shared, migration 049): one row per act or amending act, with enacted, gazette, effective and public-known dates kept separate.
- Lineage: every row references `wds.source_snapshots(source_id, snapshot_sha256)`.

## Source-to-column mapping

| Column | Normattiva | Piemonte BU / Arianna | gesetze-im-internet | BOE |
| --- | --- | --- | --- | --- |
| `text_original` | article text (art. 20) / c. 5 lead-in + lett. b | c. 2 lead-in + lett. g | § 3d Abs. 1 / Abs. 4 | 95.6 lead-in + a) / b) |
| `valid_from`, `valid_to` | "Testo in vigore dal/al" | art. 7 "entra in vigore il 1° aprile 2016"; current text undated | none (current text only) | `fecha_vigencia` |
| `payable_share` | "esenti" → 0; "ridotto ad un quarto" → 0.25 | "Sono esentati" → 0 | "Von der Steuer befreit" → 0 | — |
| `max_reduction_pct` | — | — | — | "hasta el 75 por ciento" → 75 |
| `duration_years` | "cinque anni" → 5 | NULL (DISC-EVT-001) | "für zehn Jahre" → 10 (Abs. 1 only) | — |
| `eligibility_from/to`, `benefit_end_cap` | — | — | "vom 18. Mai 2011 bis 31. Dezember 2030", "längstens … 31. Dezember 2035"; Abs. 4 "vom 18. Mai 2016 bis zum 31. Dezember 2030" | — |
| events | act title, GU date, first version start; amendment notes | BU header and art. 7 | `<standangabe>` | `fecha_publicacion`, `fecha_vigencia` |

## Profile of the 15 output rows

| Field | Non-null |
| --- | ---: |
| `payable_share` | 13 |
| `max_reduction_pct` | 2 |
| `duration_years` | 4 |
| `eligibility_from` | 2 |
| `benefit_end_cap` | 1 |
| `valid_from` | 12 (earliest 1953-02-25) |
| `valid_to` | 7 |
| `quality_flag` | 6 |

Benefit types: 7 exemptions, 6 reductions, 2 optional municipal reduction caps. Validity bases: 9 Normattiva version intervals, 3 current consolidations (undated), 2 BOE `fecha_vigencia`, 1 stated effective date.

## v2 extension (2026-12-02, snapshot `20261202T151342Z`)

| Source | Files | Structure used |
| --- | --- | --- |
| Arianna l.r. 23/2003 timeline page + 20 point-in-time versions (V0–V19) | 21 HTML (cp1252) | Timeline JSON `"nota":"dal dd/mm/yyyy al dd/mm/yyyy"`, `"urn":…@date`, `"label":"Vn"`; in each version: lead-in of art. 5 c. 2 and letter g up to the next letter; amendment notes `[n]` name the amending act |
| Consiglio Valle d'Aosta l.r. 16/2019 (testo storico), l.r. 28/2023 (vigente, storico) | 3 HTML (cp1252) | Title line with `(B.U. del <date>, n. <n>)`; articles and commi as plain text; final articles state entry into force |
| Trento Codice provinciale l.p. 10/1998 | 1 HTML fragment (UTF-8, POST response) | Header `Testo aggiornato al <date>`; art. 4 commi `6 duodecies.` etc.; "Note al testo" list the amending acts |
| BOE metadata RDL 2/2004 | 1 XML | `fecha_disposicion`, `fecha_publicacion`, `fecha_vigencia` |
| Lombardia circular 4/2025 | 1 PDF | Evidence only (DISC-EVT-005); not transcribed |

Design change: migration [060](../../../database/schema/060_policy_benefits_validity_basis.sql) adds two validity bases (`ARIANNA_VERSION_INTERVAL`, `STATED_ENTRY_INTO_FORCE_RULE`) to `CK_policy_benefits_basis`; no column, key or table change. Profile of the v2 output: 22 benefit rows (national 9, IT-21 6, IT-23 2, IT-TN 1, DE 2, ES 2), 12 events.
