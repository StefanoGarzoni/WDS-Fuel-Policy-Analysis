# Events, News & Geopolitical Shocks

A dated evidence layer for policies, public statements, supply shocks and energy-market decisions.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Events, News & Geopolitical Shocks** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`policy-timeline/`](./policy-timeline/README.md) | [Normattiva/Gazzetta policy event ledger](https://www.normattiva.it/) | Verified primary legal event dates, scopes and amendments. | Event-based | S02 · Catalogued | `wds.policy_events` (candidate) |
| [`geopolitical-news/`](./geopolitical-news/README.md) | [Geopolitical event registry](https://www.consilium.europa.eu/en/policies/sanctions-against-russia/timeline-sanctions-against-russia/) | Sanctions, supply disruptions and international events around price shocks. | Event-based | S02 · Catalogued | `wds.news_events` (candidate) |
| [`gdelt-news/`](./gdelt-news/README.md) | [GDELT 2.0 global news events](https://www.gdeltproject.org/data.html) | News metadata, event terms, coverage/tone and country. | 15-minute updates / event feed | S02 · Catalogued | `wds.news_events` (candidate) |
| [`official-press/`](./official-press/README.md) | [Italian government and EU press releases](https://www.mimit.gov.it/it/notizie-stampa) | Announcements, official statements, press conferences, legislative explanations. | Publication date | S02 · Catalogued | `wds.news_events` (candidate) |
| [`opec-decisions/`](./opec-decisions/README.md) | [OPEC production decisions and communications](https://www.opec.org/) | Oil supply decisions and expectations affecting Brent, refinery feedstock. | Announcements / monthly | S02 · Catalogued | `wds.market_events` (candidate) |
| [`eu-sanctions/`](./eu-sanctions/README.md) | [EU energy-sanctions and policy communications](https://www.consilium.europa.eu/en/policies/sanctions-against-russia/) | EU-wide restrictions on Russian energy trade, dates and scope. | Event-based | S02 · Catalogued | `wds.policy_events` (candidate) |

**S01/S02 desk assessment (2026-12-03):** reuse terms, coverage and access per dataset, plus open decisions D1–D4 that block S03: [S02_CATEGORY_ASSESSMENT_20261203.md](S02_CATEGORY_ASSESSMENT_20261203.md). No data acquired yet.

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Legislation, press releases, GDELT events, OPEC decisions, sanctions and geopolitical timelines.

**Analysis convention:** Deduplicate syndicated reports, distinguish media description from confirmed event, and retain published-at, event-at and legal effective-at timestamps.

[Collection workflow and SQL-compatible data contract](../README.md).
