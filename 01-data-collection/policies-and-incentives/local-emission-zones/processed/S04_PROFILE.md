# S04 — Source profile and logical design (2026-12-01)

Profiled with `pdftotext` 4.00 on snapshot `20261201T170940Z` (47 files: page, 44 PDF/PNG attachments, legal notice, `robots.txt`). Two pairs of attachments are byte-identical (both DGR 3606 act and annex are linked twice).

## Document inventory and treatment

File numbers are the prefixes in the snapshot folder.

| Files | Content | Treatment |
| --- | --- | --- |
| 07, 43 | DGR 3606, 28/09/2020, act (two identical copies) | Enacted date |
| 08, 44 | Annex 1 of DGR 3606 (two identical copies) | **Normalized** rules and conditions (from 08) |
| 40 | DGR 1008, 25/09/2023, act and annexes | **Normalized**: Annex 1 only; MoVe-In thresholds and temporary measures excluded |
| 39 | DGR 2634, 24/06/2024, act and 7 annexes | Enacted date and copy check of Annex 1; other annexes excluded |
| 06 | Annex 1 of DGR 2634 | **Normalized** rules and conditions |
| 35 | DGR 4843, 28/07/2025, act without Annex 1 | Euro 5 area and replacement clause |
| 03 | DGR 6846, 28/09/2026, act and Annex 1 | **Normalized**: postponement, Annex 1, and the restated 4843 Euro 5 calendar |
| 01, 02 | Fascia 1 and Fascia 2 municipality lists, "settembre 2026" | **Normalized** membership |
| 00, 04, 34 | Web page, infographic, FAQ of November 2026 | Cross-check only, never the source of a value (FAQ) or context |
| 05 | Zone map (PNG) | Excluded: image |
| 09-14 | Decrees 10379/2015, 11254/2008, 11447/2008 and annex, two street lists | Excluded: excluded road sections, geometry not modelled |
| 15-33 | Derogation maps | Excluded: maps; 13 have no extractable text |
| 36 | Annex 2 of DGR 4843 (MoVe-In thresholds) | Excluded: kilometre allowances not modelled |
| 37, 38 | Annexes 3 and 4 of DGR 4843 (burning, effluents) | Excluded: not vehicle access |
| 41, 42 | DGR 4993/2021 and annex (participation criteria) | Excluded: no restriction rule |
| — | 11 page links in biomass, burning and effluent folders | Not downloaded; listed as excluded in the manifest |
| — | `note_legali.html`, `robots.txt` | Access and reuse evidence |

Second run `20261201T171201Z`: one request for Annex 1 of DGR 4843 failed (LEZ-002); no file stored.

## Observed fields and coverage

- The acts are prose. An Annex 1 has: vehicle group (A1 motor vehicles except M3 public-transport buses; A2 two-stroke mopeds and motorcycles; A3 M3 public-transport buses), homologation directives and printed Euro label, days, hours, season, an application-area section (B), and condition sections (MoVe-In, exclusions, derogations, suspension, enforcement).
- Fuel is printed for A1 and A3, not for A2. Vehicle categories are not broken down in A1 except for Euro 5.
- Dates printed: session date; annex start for 3606 (2021-01-11), 1008 (2024-04-01), 2634 (2024-10-01). The 4843 and 6846 annexes apply from publication in the BURL, which was not acquired. No announcement date is stated.
- Lists: position, municipality name, two-letter province. 207 Fascia 1 and 353 Fascia 2 rows. No ISTAT codes.
- No acquired document gives the full amendment history before 2021 or between versions.

## Logical entities and keys

Physical design: [migration 054](../../../database/schema/054_access_restrictions.sql), depending only on 001.

| Table | Grain and natural key (all with `source_id`, snapshot SHA) | Content |
| --- | --- | --- |
| `wds.access_restrictions` | jurisdiction, act, record type, vehicle category, fuel, Euro class, area | One rule or planned date as stated by one act |
| `wds.access_restriction_conditions` | act, condition type | Verbatim Italian text of one condition section |
| `wds.access_restriction_zone_municipalities` | zone code, list position | One municipality in one dated list |

Season and time regime are attributes: within one act each key has exactly one. A future act with two regimes for one key would require extending the key.

## Source-to-column mapping (`wds.access_restrictions`)

| Source element | Column |
| --- | --- |
| "DELIBERAZIONE N. ... Seduta del" | `act_code`, `enacted_date` |
| A1 / A2 / A3 heading | `act_section`, `vehicle_category` |
| Fuel words in the class line | `fuel` (`not_stated` for two-stroke) |
| Printed class label | `euro_label_original`, `euro_class` |
| Section B bullet | `area_text_original` (original), `area_code` (derived), `zone_definition_act` |
| Days, hours, season sentence | `days_code`, `all_day`, `time_from`, `time_to`, `season_from_mmdd`, `season_to_mmdd` (null when not stated) |
| Annex start, Euro 5 calendar, postponement | `effective_date`, `effective_basis` |
| Replacement clause of the next acquired act | `replaced_by_act`, `replacement_effective_date` |
| PDF page index (1-based, not the printed number) | `evidence_page` |
| Not stated by any acquired document | `announced_date` (null) |
| Manifest | `source_snapshot_sha256`, `supporting_snapshot_sha256`, `retrieved_at_utc` |

`jurisdiction_code` is `IT-25` (ISO 3166-2, Lombardy); this code is assigned by the project, not printed in the acts.

## ER entry

The coordinating session added the entry to [ER.md](../../../database/ER.md) on 2026-12-01 and synchronized the database README, source registry and category catalog.