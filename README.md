# WDS Fuel Policy Analysis

**Fuel Prices, Energy Policies and Electric Vehicle Adoption — The Italian Case**

Web and Data Science research on the relationships between Italian petrol/diesel pump prices, global petroleum markets, taxes, environmental policy and electric-vehicle adoption.

## Research focus

- **Collection and processing horizon:** 1970-01-01 through the most recent source-published observation as of acquisition, **only when that source actually covers the period**. Preserve all original available years, with no fabricated pre-source values.
- **Italy:** primary scientific analysis (2019–2025), with all available older/newer observations retained for data engineering and forecasting.
- **European reference:** France, Germany and Spain for a small set of comparable indicators.
- **Main questions:** What drives pump prices? How do fiscal and EV policies relate to prices and demand? Which variables improve forecasts?
- **Evidence rule:** associations, identified policy effects and future predictions are reported as distinct claims.

## Integrated build checkpoint (2026-12-05)

**29/31 frozen primary datasets integrated on local SQL Server 2022; 13,748,528 physical rows, 64 tables, migrations 001–068.** [B03E2 evidence review](01-data-collection/database/b03e2_review_20261205.json) · [B03F0 capacity PASS](01-data-collection/database/b03f0_review_20261208.json) · [B03F1 first-quarter candidate](01-data-collection/database/B03F1_INTEGRATED_LOAD_20261208.md) · [Build/restore contract](01-data-collection/database/BUILD_RESTORE.md). Later-category work is tracked independently; final backup and independent restore remain open.

## Global database implementation (2026-12-09)

[DB01 static reconciliation PASS](01-data-collection/database/db01_static_reconciliation_20261209.json): 1,392/1,392 final path/blob references and 81/81 migrations. [DB02 cumulative loader and delivery plan](01-data-collection/database/GLOBAL_DB_IMPLEMENTATION_20261209.md) supersedes manual B03F1; single run for all 47 MIMIT quarter pairs, live preflight PASS and 11/47 historical quarters completed (101,558,899 historical rows). DB02 voluntarily stopped during 2017Q3; partial history retained and not globally certified. B03E2 remains the certified pre-history baseline. No final release claim.

## Phase 1 source handoff complete (2026-12-09)

**42/42 active datasets have scoped S09 certification; GDELT is excluded (D13).** 13 fuel market, 8 policy, 10 electric mobility, 7 socioeconomic demand and 4 events/news. The final schema inventory has 81 numbered migrations and 95 physical table definitions. S09 does not imply full historical coverage or deployment of the single persistent database.

[Current handoff](01-data-collection/PHASE1_GLOBAL_HANDOFF_20261208.md) · [Global dataset/asset/migration index](01-data-collection/gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json) · [Current ER and dictionary](01-data-collection/database/ER_CURRENT_INDEX_20261208.md). Final source handoff acceptance PASS; see [closure record](01-data-collection/PHASE1_CLOSURE_20261209.md). The single physical database is a separate workstream and remains incomplete.

## Phase 2.5 — Database Engineering & Optimization (2026-12-09)

OPT06B R3 C4/C5 SQL candidate PASS (owner evidence ZIP independently reviewed); OPT07A live census candidate implemented, runtime pending. Fixed PC only: [two database profiles](02.5-database-engineering/README.md), Analytical (default) and Full (optional). The source scope, certificates and prior build evidence remain intact. The analytical candidate is populated; global semantic acceptance, final backup and independent restore remain open. No completed delivery or Full certification is claimed. [Literature replication matrix](02-literature-review/SYNTHESIS.md#handoff-to-phase-03) identifies analyses needing station-level history.

## Repository map

| Phase / directory | What you find inside | Why it exists |
| --- | --- | --- |
| **[01 · Data Collection & Integration](01-data-collection/README.md)** | Five dataset categories → source folders → raw/processed data, ingestion code and discrepancy records | Builds comparable, provenance-backed facts |
| **[02 · Literature Review & Related Work](02-literature-review/README.md)** | Relevant studies, data, methods, published findings and links to our research | Establishes the state of the art |
| **[02.5 · Database Engineering & Optimization](02.5-database-engineering/README.md)** | Analytical and full SQL database profiles, aggregation contracts, ER, build/restore, performance evidence | Delivers reproducible databases suited to different research grains |
| **[03 · Statistical & AI-Assisted Analysis](03-statistical-ai-analysis/README.md)** | EDA, statistical inference, policy-event studies, figures, ML and benchmarking | Produces the project's original analytical results |
| **[04 · Time-Series Forecasting](04-time-series-forecasting/README.md)** | Historical backtests, temporal features and petrol/diesel forecasting models | Evaluates out-of-sample prediction |
| **[05 · Agentic Analytics Platform](05-agentic-dashboard/README.md)** | Analytics dashboard, ingestion agent and analytical research agent | Makes evidence queryable and extensible |
| **[06 · Reporting & Presentation](06-reporting-and-presentation/README.md)** | Technical report, results, bibliography, figures and presentation materials | Communicates reproducible conclusions |
| **[CONTRIBUTING.md](CONTRIBUTING.md)** | Dataset contracts, error-handling rules and collaboration conventions | Keeps all phases consistent |

## How to navigate

```text
README.md                         ← project goals and phases, including Phase 2.5
└── 01-data-collection/README.md ← dataset-category map and collection workflow
    └── <category>/README.md     ← datasets in the category, with links and purpose
        └── <dataset>/README.md  ← individual source, columns, files and processing
            ├── DISCREPANCIES.md ← data-quality issues, evidence and corrections
            ├── raw/             ← immutable source snapshots
            ├── processed/       ← normalized tables and validation reports
            └── *.py / *.sql     ← reproducible ingestion, QA and database code
```

Directories for files, scripts and outputs are source-specific: only artifacts relevant to a given dataset are stored there. Dataset README pages link the files present in their own folder.

## End-to-end data flow

**Research question → required variables → source discovery → raw snapshots → validation and verified corrections → certified source facts → related work → Phase 2.5 database profiles and integrated views → original statistical and AI-assisted analysis → forecasting → scientific report.**

[Explore the five dataset categories and full workflow](01-data-collection/README.md). Numeric results remain traceable to their source files, transformations and validation evidence.

**Artifact preservation:** the private GitHub repository is the authoritative project archive. All research inputs, outputs, code and evidence must be retrievable from dataset paths or immutable GitHub Release assets indexed there. Local copies are caches/backups; source rights exceptions must be explicit. [Phase storage contract](01-data-collection/README.md#large-immutable-source-archives).

[OPT07 integrated acceptance](02.5-database-engineering/analytical/OPT07_ACCEPTANCE.md) · [R3 evidence review](02.5-database-engineering/analytical/evidence/opt06b_r3_review_20261210.json).


**2026-12-11 OPT07A R2 PASS:** verified evidence archive, 107 tables, 43,069,215 physical rows, 70 views, 23 inline table-valued functions, 124 foreign keys; 52 OPT06B receipts and 182 MIMIT partitions reported PASS. OPT07B read-only core semantic/cross-source regression candidate implemented; runtime pending. See [current gate](02.5-database-engineering/analytical/OPT07B_SEMANTICS.md). Final delivery and Full certification remain open.


**2026-12-11 OPT07B runtime PASS:** 42 dataset routes, exact live inventories, 564 national / 11,796 regional monthly groups, 287,541,095 comparable MIMIT observations, 336 unique smoke-panel rows over 84 months. Independent ZIP SHA/CRC and eight additive-statistic CSV reconciliation PASS. Core semantic gate accepted within documented limits; OPT08A backup candidate implemented, runtime pending. See [backup gate](02.5-database-engineering/analytical/OPT08A_BACKUP.md). Final release and independent restore remain open; Full not certified.


**2026-12-11 OPT08A R2 PASS:** verified evidence and manifest; 5,335,990,272-byte backup, ten chunks, 138.315 seconds, 107 tables / 43,069,215 rows. Root setup and private prerelease upload/independent restore candidates implemented, runtime pending. See [delivery gate](02.5-database-engineering/analytical/OPT08B_DELIVERY.md). Full/rebuild remain uncertified; final release not yet promoted.
