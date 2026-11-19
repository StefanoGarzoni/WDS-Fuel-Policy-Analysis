# Contribution Guidelines

## Workflow
1. For collaborative changes, prefer narrow branches and pull requests. Direct commits to `main` are possible for agreed maintainer maintenance; always ensure teammate changes are preserved.
2. Each source gets a README with official dataset URL, license/terms, research purpose, original period and grain, fields, keys, units, acquisition method, source release/retrieval timestamps and quality tests.
3. Preserve raw snapshots byte-for-byte, maintain checksums and only redistribute content when permitted. Keep parsers and derived outputs reproducible.
4. No passwords, API tokens, private datasets, machine-specific absolute paths or bytecode in Git. Credentials are read from environment variables.
5. Use ISO country codes (`IT`, `FR`, `DE`, `ES`), ISO dates, explicit period and product labels, source IDs and unit-aware transformations.
6. Preserve original daily/weekly/monthly/annual grains. Derived views can aggregate with explicit rules but must not create artificially independent samples.
7. Separate observation date, public-release date, retrieval date and policy announced/effective dates. Time-series experiments must not know future revisions/outcomes.
8. Validate schema, unique keys, missing periods, numerical ranges, tax arithmetic and agreement among sources before analysis.

## Existing dataset import tools
- `01-data-collection/fuel-market/mase-monthly-prices/load_to_sqlserver.py`
- `01-data-collection/fuel-market/refinery-capacity/load_to_sqlserver.py`

Both are **preview-only by default** and accept `--apply` to write to a configured SQL Server. Set `WDS_DB_SERVER`, `WDS_DB_NAME`, `WDS_DB_DRIVER`, `WDS_DB_USER` and `WDS_DB_PASSWORD` from your local environment. See `.env.example` for variable names (it contains no secrets).

The scripts deliberately preserve existing table structures/units. Do not run them against a shared database without checking schema compatibility and backing up important data. Older committed scripts contained an embedded password: if it was real, rotate it; moving/removing a file does not erase Git history.
