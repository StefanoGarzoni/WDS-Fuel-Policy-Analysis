# Events, News & Geopolitical Shocks

A dated evidence layer for policies, public statements, supply shocks and energy-market decisions.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Events, News & Geopolitical Shocks** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`policy-timeline/`](./policy-timeline/README.md) | [Normattiva (Italian fuel-price acts, scope D4)](https://www.normattiva.it/) | Verified primary legal event dates, scopes and amendments. | Event-based | [S09 · Analysis Ready](./policy-timeline/CERTIFICATION.md) (191 of 290 events certified, restrictions listed) | `wds.policy_events` + `wds.fuel_excise_rates` (DDL [069](../database/schema/069_fuel_excise_rates.sql), disposable SQL verified) |
| [`gdelt-news/`](./gdelt-news/README.md) | [GDELT 2.0 global news events](https://www.gdeltproject.org/data.html) | News metadata, event terms, coverage/tone and country. | 15-minute updates / event feed | S02 · Catalogued | `wds.news_events` (candidate) |
| [`official-press/`](./official-press/README.md) | [Italian government and EU press releases](https://www.mimit.gov.it/it/notizie-stampa) | Announcements, official statements, press conferences, legislative explanations. | Publication date | S02 · Catalogued | `wds.news_events` (candidate) |
| [`opec-decisions/`](./opec-decisions/README.md) | [OPEC production decisions and communications](https://www.opec.org/) | Oil supply decisions and expectations affecting Brent, refinery feedstock. | Announcements / monthly | S02 · Catalogued | `wds.market_events` (candidate) |
| [`eu-sanctions/`](./eu-sanctions/README.md) | [EUR-Lex / Cellar: EU restrictive measures (Russia, Iran)](https://eur-lex.europa.eu/eli/reg/2014/833/oj/eng) | EU-wide restrictions on Russian and Iranian energy trade (scope D5), dates and scope. | Event-based | [S09 · Analysis Ready](./eu-sanctions/CERTIFICATION.md) (restrictions listed) | `wds.policy_events` + `wds.sanction_energy_provisions` + `wds.sanction_act_regimes` (DDL [070](../database/schema/070_sanction_energy_provisions.sql), disposable SQL verified) |

**S01/S02 desk assessment (2026-12-03):** reuse terms, coverage and access per dataset, plus decisions D1–D6 (D2, D3 still open): [S02_CATEGORY_ASSESSMENT_20261203.md](S02_CATEGORY_ASSESSMENT_20261203.md). Data acquired since then: `eu-sanctions` and `policy-timeline` (S03, 2026-12-03). Both are now S09 (2026-12-04); D7 for `policy-timeline` is in the [S02 addendum](S02_POLICY_TIMELINE_ADDENDUM_20261204.md).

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
