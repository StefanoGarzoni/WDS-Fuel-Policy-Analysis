# S04 - Profile and logical schema (2026-12-01)

No database write is part of S04. The design was written before the S06 files and the S07 run.

## Raw inputs

134 files (6,499,642 bytes) in four snapshot folders retrieved 2026-12-01 22:43:50Z - 22:47:19Z, plus one retry that stored nothing (2 failed rows). 5 failed manifest rows in total: 4 HTTP 404 (2 EU consolidated versions, twice) and 1 Gazzetta Ufficiale page rejected.

| Kind | Files | Bytes | Native form |
| --- | ---: | ---: | --- |
| `eu_text` | 11 | 1,065,235 | XHTML rendition of the Official Journal text, English; first line is the OJ date, then act number and title |
| `eu_consolidated_text` | 4 | 672,076 | XHTML, non-authentic (AFIR 2025-04-14 and 2026-01-08; Directive 2020-05-24 and 2021-11-12) |
| `eu_metadata` + `query` | 5 + 5 | 10,229 + 3,884 | SPARQL CSV `(celex, k, v)` (dates 53 rows, OJ publication 7, relations 9, consolidation list 6) and the query text; `based_on` has its own columns |
| `eu_landing_page`, `legal_notice` | 1 + 1 | 705,122 + 135,304 | EUR-Lex pages, provenance and reuse evidence only |
| `it_act` | 11 | 2,238,253 | Normattiva act page: title, "Entrata in vigore", Gazzetta reference, article index |
| `it_article` | 59 | 1,327,156 | One article version with "Testo in vigore dal [al]"; amendments in `(( ))`; article notes quote other acts |
| `it_article_updates` | 32 | 78,934 | Amendment notes: amending act, Gazzetta date, provision |
| `terms`, `it_ministry_page` | 4 + 1 | 151,608 + 111,841 | Normattiva legal notice and robots, MIT legal notice and robots, PNIRE landing page (no plan file) |

## Profile findings

- **Dates are of five kinds** and must not be merged: signature (`document_date`/`enacted_date`), publication (OJ or Gazzetta), entry into force, application ("shall apply from") and deadline ("by 31 December 2025"). EU acts state entry into force as a rule (20th or next day after publication) and application as a date or a relative period; the provider metadata mixes both in one `entry_into_force` property (AFIR-002).
- **Application can precede entry into force.** Three 2025 acts apply from 2025-04-14 but enter into force on 2025-07-08 or 2025-04-23; two of them apply before their own Official Journal date (AFIR-005). They are loaded as printed.
- **Publication date is missing in provider metadata for 4 of 11 acts**; the OJ header of each text prints it (AFIR-001).
- **Targets are multi-metric.** One AFIR paragraph states a pool power, an individual point power, a number of points and a distance. Lead-in sentences carry the deadline or the distance for several sub-points. Numbers use the decimal comma and a space as thousands separator (`1,3 kW`, `1 400 kW`). Percentages are shares of network length. Directive 2014/94/EU states only "an appropriate number" with a deadline: no numeric target exists.
- **Addressees differ:** Member States, operators, municipalities, the Commission, ARERA, distribution operators. A deadline is therefore not always a Member State target.
- **Italian wording changes.** Each Normattiva version has a validity interval; the same obligation can be replaced (DL 76/2020 art. 57 c. 6 "one point per 1,000 inhabitants" until 2021-12-14, c. 7 "one point per six electric vehicles" from 2021-12-15). Italian deadlines are mostly relative ("within six months of entry into force of the conversion law") and are not converted.
- **No Italian PNIRE plan text is available** (AFIR-IT-002), so no numeric Italian plan target exists in the data.
- Provider relations list 9 legal acts and 18 non-legislative documents for the two base acts; only legal acts are in scope.

## Logical design

Two entities, reusing the shared table where it fits.

| Entity | Table | Why |
| --- | --- | --- |
| Legal event per act | `wds.policy_events` ([049](../../../database/schema/049_policy_events.sql), unchanged) | Already holds `announced_date`, `enacted_date`, `effective_date`, `gazette_publication_date`, `public_known_date` with evidence hashes. `program_code` stays null |
| Obligation per provision, wording and metric | `wds.charging_obligations` (new, [055](../../../database/schema/055_charging_obligations.sql)) | `policy_events` has no column for target value, unit, scope or addressee. `wds.vehicle_regulation_obligations` ([053](../../../database/schema/053_vehicle_regulation_obligations.sql)) was reviewed and not reused: it is specific to vehicle scope, Euro class and share in percent, so adding multi-metric targets would overload it |

Migration number 055 was the next free one at the time (054 existed; no 055 or higher in `database/schema/`).

| README core field | Column |
| --- | --- |
| regulation | `act_code` (provision owner), `event_code` (act that set the wording), `provision` |
| charging deployment target | `metric_code`, `comparator`, `target_value`, `target_unit` (original unit), `target_text` (as printed) |
| road/urban scope | `scope_code`, `road_scope`, `addressee` |
| deadline | `deadline_date` ("by", only when written in the quote), `deadline_text`; relative deadlines are a metric `RELATIVE_DEADLINE` |
| application | `application_date` ("from", only when written) |
| announced / enacted / effective | `policy_events.announced_date` (null: no proposal acquired), `enacted_date`, `effective_date` |
| expiry / replacement | `obligation_type` `ACT_REPEAL`; `wording_valid_from`, `wording_valid_to` (Italian versions) |
| obligation | `obligation_type`, `quote_original`, `condition_note` (lead-in sentence and notes) |
| information time | `public_known_date`; retrieval time in `wds.source_snapshots.retrieved_at` |
| lineage | `source_id`, `source_snapshot_sha256`, `event_snapshot_sha256`, `quality_flag` |

- **Primary key:** (`source_id`, `source_snapshot_sha256`, `obligation_id`). **Natural key (unique):** source, `act_code`, `provision`, `obligation_type`, `scope_code`, `metric_code`, `period_code`, `event_code`.
- **Foreign keys:** snapshot to `wds.source_snapshots`; (`source_id`, `event_snapshot_sha256`, `event_code`) to `wds.policy_events`.
- **Units:** kW, km, percent of network length, recharging points, months and days exactly as stated; nothing converted. Derived fields would need explicit names and are not created.
- **Forecast read:** `wds.charging_obligations_known_at(@as_of)` returns the latest wording published by `@as_of` per obligation key and hides `wording_valid_to`, which comes from later acts. A published wording is not necessarily in force: filter `application_date` and `deadline_date` separately.

## Event mapping

| `wds.policy_events` column | EU | Italy |
| --- | --- | --- |
| `enacted_date` (= `document_date`) | Signature date in the title, equal to the provider document date | Date in the act title |
| `gazette_publication_date`, `public_known_date` | Printed OJ header date (equal to the provider date where both exist) | "GU n. ... del" date of the act page |
| `effective_date` | Computed from the act's own rule (20th or next day after publication) and required to be among the provider dates | "Entrata in vigore del provvedimento" of the act page |
| `announced_date` | null (no proposal text acquired) | null |

## ER entry

Added to [ER.md](../../../database/ER.md) on 2026-12-01 (see that file for the final text):

```mermaid
erDiagram
    source_snapshots ||--o{ policy_events : "source_id + sha"
    source_snapshots ||--o{ charging_obligations : "source_id + sha"
    policy_events ||--o{ charging_obligations : "setting event: source_id + event sha + event_code"
```
