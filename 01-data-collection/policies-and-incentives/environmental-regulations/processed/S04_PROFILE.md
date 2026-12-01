# S04 - Profile and logical schema (2026-12-01)

No database write is part of S04.

## Raw inputs

74 files (22,656,820 bytes) in two runs on 2026-12-01 (17:16:50Z - 17:19:31Z), 0 failed requests.

| Kind | Files | Native form |
| --- | ---: | --- |
| `eu_text` | 18 | 15 base acts, 2 later amendments, Decision 2011/833/EU. HTML for the 8 acts before 2005, XHTML otherwise; Italian |
| `eu_metadata` + `query` | 3 + 3 | SPARQL CSV `(celex, k, v)`: 80 date rows, 14 publication rows, 76 relation rows |
| `it_act` | 6 | Act page: title, entry into force, Gazzetta date, article-version links |
| `it_article` | 22 | One article segment per version, with "Testo in vigore dal [al]"; amendments in `(( ))` |
| `it_article_updates` | 16 | Official amendment notes: amending act, Gazzetta date, provision |
| `it_annex` | 3 | D.Lgs. 187/2021 annexes: images only |
| `terms` | 3 | Normattiva legal notice, two robots files |

The first run used the script before the extra-CELEX mode used by the second run was added; the fetch logic is the same.

## Profile findings

- Cellar returns several entry-into-force and end-of-validity values per act (they include deferred application and repeal dates).
- The publication query has no row for Regulation (EU) 2024/1257 (ENV-010).
- Article versions change for reasons unrelated to the extracted comma (for example Law 190/2014 has 92 versions of commi 201-300).
- EU texts state different dates for new types and new vehicles and for vehicle classes: one provision yields several rows.
- Legal texts do not always name an emission class (null) or use annex row labels (`row A`, `row B1`). Euro labels not written in the cited text are **not** assigned.

## Logical design

Two entities. `wds.policy_events` ([049](../../../database/schema/049_policy_events.sql), reused unchanged; `program_code` null) holds one legal event per act. It has no column for jurisdiction, vehicle scope, obligation or expiry, so [053](../../../database/schema/053_vehicle_regulation_obligations.sql) adds `wds.vehicle_regulation_obligations`.

| README core field | Column |
| --- | --- |
| law identifier | `act_code` (provision owner), `event_code` (act that set the wording), `provision` |
| jurisdiction | `jurisdiction`, `territory` |
| vehicle scope | `scope_code`, `vehicle_scope`, `emission_class` |
| adopted | `policy_events.enacted_date` |
| effective | `policy_events.effective_date` (act); `application_date`, `application_end_date` (obligation) |
| expiry | `act_repeal_date` with `repeal_evidence_sha256`; superseded wording: `wording_valid_to` |
| obligation | `obligation_type`, `min_share_pct`, `quote_original`, `condition_note` |
| information time | `public_known_date`; retrieval time in `wds.source_snapshots.retrieved_at` |
| lineage | `source_id`, `source_snapshot_sha256`, `event_snapshot_sha256` |

- **Primary key:** (`source_id`, `source_snapshot_sha256`, `obligation_id`). **Natural key (unique):** source, `act_code`, `provision`, `obligation_type`, `scope_code`, `emission_class`, `period_code`, `event_code`. `territory` is fixed by the provision.
- **Foreign keys:** snapshot to `wds.source_snapshots`; (`source_id`, `event_snapshot_sha256`, `event_code`) to `wds.policy_events`.
- **Units:** shares in percent as published; no conversion.
- **Forecast read:** `wds.vehicle_regulation_obligations_known_at(@as_of)` returns the latest wording published by `@as_of` and does not expose repeal dates, which come from later acts.

## Event mapping

| `wds.policy_events` column | EU | Italy |
| --- | --- | --- |
| `enacted_date` (= `document_date`) | Cellar document date, equal to the date in the title | Date in the act title |
| `gazette_publication_date`, `public_known_date` | Cellar OJ query / printed header | Act page or amendment note |
| `effective_date` | Earliest Cellar entry into force | "Entrata in vigore" of an acquired act page; otherwise null |
| `announced_date` | null (proposals not acquired) | null |

`event_code`, `event_type`, `event_title`, `event_url` come from the CELEX number or the Italian act type, number and year.

## ER entry

Added to [ER.md](../../../database/ER.md) on 2026-12-01:

```mermaid
erDiagram
    source_snapshots ||--o{ policy_events : "source_id + sha"
    source_snapshots ||--o{ vehicle_regulation_obligations : "source_id + sha"
    policy_events ||--o{ vehicle_regulation_obligations : "setting event: source_id + event sha + event_code"
```
