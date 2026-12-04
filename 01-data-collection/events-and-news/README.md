# Events, News & Geopolitical Shocks

A dated evidence layer for policies, public statements, supply shocks and energy-market decisions.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Events, News & Geopolitical Shocks** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`policy-timeline/`](./policy-timeline/README.md) | [Normattiva (Italian fuel-price acts, scope D4)](https://www.normattiva.it/) | Verified primary legal event dates, scopes and amendments. | Event-based | [S09 · Analysis Ready](./policy-timeline/CERTIFICATION.md) (191 of 290 events certified, restrictions listed) | `wds.policy_events` + `wds.fuel_excise_rates` (DDL [069](../database/schema/069_fuel_excise_rates.sql), disposable SQL verified) |
| [`gdelt-news/`](./gdelt-news/README.md) | [GDELT 1.0 + 2.0 events and GKG, filtered (D11)](https://www.gdeltproject.org/data.html) | News metadata, event terms, coverage/tone and country. | 15-minute updates / event feed | Closed after S03 pilot ([D13](S03_GDELT_CLOSURE_DECISION_20261204.md)); not used | none (closed, D13) |
| [`official-press/`](./official-press/README.md) | [MIMIT press releases (from 2022-10-22; D3, D8-D10)](https://www.mimit.gov.it/it/notizie-stampa) | Announcements, official statements, press conferences, legislative explanations. | Publication date [S09 · Analysis Ready](./official-press/CERTIFICATION.md) (1,769 of 1,799 items certified, 30 updated items excluded (OP-015); 3 of 7 act links, 1,769 adopted relevance rows; restrictions listed) | `wds.news_events` + `wds.news_event_act_links` + `wds.news_event_relevance` + `wds.news_snapshot_lineage` (DDL [071](../database/schema/071_news_events.sql)) + view `wds.v_official_press_monthly_mase` ([072](../database/schema/072_official_press_monthly_view.sql)), disposable SQL verified |
| [`opec-decisions/`](./opec-decisions/README.md) | [OPEC production decisions and communications](https://www.opec.org/) | Oil supply decisions and expectations affecting Brent, refinery feedstock. | Announcements / monthly | S02 · Catalogued | `wds.market_events` (candidate) |
| [`eu-sanctions/`](./eu-sanctions/README.md) | [EUR-Lex / Cellar: EU restrictive measures (Russia, Iran)](https://eur-lex.europa.eu/eli/reg/2014/833/oj/eng) | EU-wide restrictions on Russian and Iranian energy trade (scope D5), dates and scope. | Event-based | [S09 · Analysis Ready](./eu-sanctions/CERTIFICATION.md) (restrictions listed) | `wds.policy_events` + `wds.sanction_energy_provisions` + `wds.sanction_act_regimes` (DDL [070](../database/schema/070_sanction_energy_provisions.sql), disposable SQL verified) |

**S01/S02 desk assessment (2026-12-03):** reuse terms, coverage and access per dataset, plus decisions D1–D6 (D3 settled on 2026-12-04, see below): [S02_CATEGORY_ASSESSMENT_20261203.md](S02_CATEGORY_ASSESSMENT_20261203.md). Data acquired since then: `eu-sanctions` and `policy-timeline` (S03, 2026-12-03). Both are now S09 (2026-12-04); D7 for `policy-timeline` is in the [S02 addendum](S02_POLICY_TIMELINE_ADDENDUM_20261204.md). D3 and D8-D11 (`official-press` scope, GDELT filter) are in the [S01 decisions](S01_DECISIONS_OFFICIAL_PRESS_GDELT_20261204.md); D12 (GDELT S02 questions) is in the [S02 GDELT decisions](S02_GDELT_DECISIONS_20261204.md); `gdelt-news` is closed after its S03 pilot by [D13](S03_GDELT_CLOSURE_DECISION_20261204.md). D14 (`official-press` raw storage) is in the [S03 storage decision](S03_OFFICIAL_PRESS_STORAGE_DECISION_20261204.md) and D15 (`official-press` S05 questions) in the [S05 decisions](S05_OFFICIAL_PRESS_DECISIONS_20261204.md). D16 (`official-press` S07 registry status, snapshot lineage table, SQL types) is in the [S06 decisions](S06_OFFICIAL_PRESS_DECISIONS_20261204.md), and D17 (`official-press` S09 scope: OP-014, OP-015) in the [S08 decisions](S08_OFFICIAL_PRESS_DECISIONS_20261204.md); `official-press` is S09 (2026-12-04). Only D2 (`opec-decisions`) remains open.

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
