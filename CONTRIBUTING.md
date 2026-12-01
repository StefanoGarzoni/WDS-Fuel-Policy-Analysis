# Repository Conventions

## Navigation
Start at [README.md](README.md) → phase README → category README (Phase 01) → dataset README → source files, code and discrepancy ledger.

## Temporal policy

The default acquisition/quality/integration interval starts **1970-01-01** and continues through the newest actual observation published by each source at the date of acquisition. A provider may start later; never extrapolate missing pre-source periods. Preserve earlier authentic records if published. Do not restrict collection/QA/SQL to the 2019–2025 scientific study filter. Every newer source release requires a separately versioned immutable snapshot, discrepancy review, SQL reconciliation and updated S09 certification.

## Data acquisition and publication
1. Define the research question, measurable variable and valid geographic/temporal granularity.
2. Select an authoritative dataset; record its official URL, owner, license, units, frequency and release schedule in the dataset README.
3. Save the original download in `raw/` with stable provenance and, where appropriate, a checksum.
4. Parse into atomic records with stable primary keys and explicit type/unit conversions. Document mappings to SQL tables.
5. Validate completeness, duplicates, outliers, arithmetic, timestamps and agreement with independent sources.
6. Log anomalies in the dataset's `DISCREPANCIES.md`; allow exact-key changes in processed output only with verifiable evidence, a documented correction manifest and regression tests.
7. Write normalized CSV/SQL-ready outputs and QA reports to `processed/`; preserve raw snapshots.
8. Integrate through source-aware, time-aligned views; retain observation and public-release timestamps for forecasting.

## Code and SQL
- Use reproducible Python scripts and relative paths. Put environment-specific credentials in environment variables (`.env.example` lists names).
- No passwords, binary caches or machine-specific absolute paths in Git.
- Use transactions and non-destructive inserts/upserts; manually review corrections to external databases.
- Document SQL schema keys, units, transformation rules and test commands in the source README.
- Prefer one source per commit with meaningful messages and automated tests.

## Scientific integrity
Distinguish estimates from observations, annual stock from monthly flows, and association from causality. Do not leak future publications into a backtest. Preserve evidence and publish negative findings where relevant.

## Canonical SQL

The `01-data-collection/database/` directory defines the `wds` schema, stable source IDs and snapshot lineage. Source loaders targeting legacy `dbo.FuelPrices` / `dbo.Refineries` are not canonical loaders; use the corresponding normalized CSV and explicit `wds` importer. Schema design happens at S04; actual database installation and record-by-record validation at S07–S08.

## Dataset execution protocol

Research and acquire primary originals; profile gaps immediately and pursue source-backed recovery in a documented `gap-recovery/` workspace. Verify discrepancies before normalization; reuse compatible global entities and provenance first. Implement, run and test extraction/ETL autonomously wherever available; synchronize parent/child documentation, ER, registry, conversion and load scripts. Owner intervention only for inaccessible source downloads, real SQL/environment constraints or material scientific decisions. Provide one bounded final integration test, review real evidence, certify S09 only after all scoped gates, then integrate into main and proceed to the next dataset. Record limits and source reuse rights explicitly; no false claims of complete historical coverage.

## Mandatory post-S09 category recovery

Once all datasets of a category have scoped S09, follow [P01–P07](01-data-collection/POST_S09_RECOVERY.md). Batch gap and material complementary acquisitions, document low-value/redundant exclusions, keep documentation and ER aligned, perform one cumulative real SQL gate per dataset and close the category before starting the next. Avoid repeated micro-rounds; no relaxation of original-source or reproducibility requirements.
