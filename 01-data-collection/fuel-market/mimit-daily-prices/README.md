# MIMIT Current Daily — 08:00 Prices & Active Station Registry

**Status: S09 · Analysis Ready for the verified single-day source vintage only.** Source data manually downloaded from the MIMIT public endpoints and uploaded unchanged. [S01–S09 certification](CERTIFICATION.md) · [real data SQL Server CI #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110).

[Project](../../../README.md) → [Phase 01](../../README.md) → [Fuel Market](../README.md) → **MIMIT current daily prices**.

## Primary official source and exact grain

- [MIMIT — Prezzi praticati e anagrafica impianti](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti).
- [Official daily price CSV](https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv) · [Official current active-station registry CSV](https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv).
- Both complete original-source files internally state **`Estrazione del 2026-11-22`**, encoded UTF-8 with `|` separators. Distinguish source reference time **08:00** from every row's original `dtComu` last-communication time and from file upload/download time.
- MIMIT HTTP acquisition was unavailable inside GitHub Actions, so the two original files were **downloaded/uploaded manually manually**. Their exact hashes and every row have been audited; do not misrepresent this as an independently re-fetched original from the ministerial HTTPS endpoint.

**Source vintage boundary:** one **2026-11-22** original daily snapshot; NOT full 1970–2026 or all 2015–2026 days. The separately archived historical MIMIT quarterly price and registry sources (47 quarter pairs, 94 unchanged Release assets through 2026 Q3) are independently **S09**: [historical prices](../mimit-station-prices/CERTIFICATION.md) and [historical registry](../mimit-station-registry/CERTIFICATION.md). The project's 1970 lower bound applies **only where the provider has actually published observations**. For 2026 Q4, collect daily originals in distinct vintage folders or use the official historical quarterly source once published, without inventing unavailable days.

## Verified original data coverage (complete, no subset)

| Metric | Actual original-source / SQL verified value |
| --- | ---: |
| Raw original prices | **92,833** rows, **5** columns |
| Raw active station registry | **23,977** rows, **10 intended columns** |
| Different original fuel labels retained | **59** (standard, premium, HVO and other commercial names) |
| Distinct stations reporting prices | **21,679** |
| Distinct current active registry stations | **23,977** |
| Original broken registry pipe separators | **115**, all restored reversibly by an exact source-preserving rule |
| Unrecoverable/unmatched price-to-original-registry rows after source reconstruction | **0** |
| Missing/invalid original coordinates | **4**, source text preserved |
| Derived SQL coordinates rounded to 15 decimal places | **126**, original latitude/longitude text unchanged |
| SQL Server original price rows / original active registry rows | **92,833 / 23,977** |
| Reimport inserted facts | **0** |
| Deliberately corrupted SQL price | **Detected and transaction rolled back** |

Like the subsequently certified all-label historical normalization, this current daily S09 source **preserves every original fuel label and price row**. The canonical `fuel_type` and `price_unit` fields are populated **only** for documented unambiguous standard labels; all other exact commercial labels remain available with NULL derived classification until a validated dictionary is built. Raw data and source text are never altered or silently corrected.

## Raw, processed, QA, tests and schemas

| File / schema | Original-source purpose |
| --- | --- |
| [raw/prezzo_alle_8.csv](raw/prezzo_alle_8.csv) | Original immutable 2026-11-22 five-column MIMIT price CSV; SHA `45bf4e59513f52e2cd2faf6e2c2f1cce9ecba7522ab6dd667a2eb4fc4f87664c` |
| [raw/anagrafica_impianti_attivi.csv](raw/anagrafica_impianti_attivi.csv) | Original immutable active registry CSV; SHA `88aa720926d15ba0734ea67f5efb198c17ab2b3a250da3393b7f9ee90048514e` |
| [raw/README.md](raw/README.md) | Original provenance limitations and requirements for future daily vintages |
| [processed/mimit_daily_prices_2026-11-22.csv.gz](processed/mimit_daily_prices_2026-11-22.csv.gz) | Every original daily price, source label, source SHA, exact day, last communication, price/unit and record-index evidence |
| [processed/mimit_daily_registry_2026-11-22.csv.gz](processed/mimit_daily_registry_2026-11-22.csv.gz) | All registry stations, complete source metadata/coordinates and explicit source-row repair rule/index |
| [processed/validation_report.json](processed/validation_report.json) | Complete source-wide statistics, original anomalies, affected registry rows and exact original SHA |
| [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json) | Verified SQL row counts, 0 missing exact-day joins, idempotency, original source fingerprints and rollback |
| [audit_daily.py](audit_daily.py) | Forensic check of both original source byte files and actual pipe-delimited physical source rows |
| [normalize_daily.py](normalize_daily.py) | Full-source source-to-processed deterministic reversible transformation, 115 exact vendor pipe reconstructions |
| [load_daily_sqlserver.py](load_daily_sqlserver.py) | Original-SHA-replaying transactional real SQL Server loader with exact row comparisons and a no-op second import |
| [test_normalize_daily.py](test_normalize_daily.py) | All-source regression and synthetic original vendor-delimiter, empty-fragment and coordinates tests |
| [DISCREPANCIES.md](DISCREPANCIES.md) / [CERTIFICATION.md](CERTIFICATION.md) | Data quality issues, provenance limits and S01–S09 proof |

## SQL model, time-safe join

Stable source ID `FUEL_MARKET__MIMIT_DAILY_PRICES` from [source catalog](../../database/source_catalog.csv); two distinct original SHA-256 identities in `wds.source_snapshots`.

- **Original price facts:** `wds.station_fuel_prices`, [schema 007](../../database/schema/007_station_fuel_prices.sql); key source + source-reference day + station + **exact original** fuel label + self/served. `dtComu` is the original last price-communication timestamp, **not** a new daily event or the effective date.
- **Original active-station facts:** `wds.stations` and `wds.station_registry_snapshots`, [schema 008](../../database/schema/008_station_registry_snapshots.sql), keyed by source + day + station. Original strings for manager, brand, name, address, municipality/province and full-precision original coordinate text are preserved. Derived numeric latitude/longitude are 15-decimal SQL values and can be NULL/flagged.
- **Source-consistent view:** `wds.v_mimit_current_daily_price_registry` [schema 019](../../database/schema/019_mimit_current_daily_join_view.sql) performs a **left join by price source, exact original 08:00 day, station ID**; all **92,833** original price rows matched exact-day station attributes in real SQL.
- Current live data are **not** joined to the historical source's same-day view [009](../../database/schema/009_station_price_registry_view.sql) or used to overwrite historical station attributes. The historical datasets' separate source IDs remain distinct.

**Actual SQL Server 2022 execution:** [S09 run #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110) verified all original values, source SHA FK, same-day geography, second import **0** new facts and deliberate price mutation/rollback. The database was **ephemeral in GitHub Actions**, not a persistent deployed WDS database.

## Replay and later dates

```bash
python -m unittest discover -s 01-data-collection/fuel-market/mimit-daily-prices -p 'test_*.py' -v
python 01-data-collection/fuel-market/mimit-daily-prices/normalize_daily.py
python 01-data-collection/fuel-market/mimit-daily-prices/load_daily_sqlserver.py
# Explicit authorized SQL Server only: ODBC Driver 18, pyodbc and WDS_DB_*
python 01-data-collection/fuel-market/mimit-daily-prices/load_daily_sqlserver.py --apply
python 01-data-collection/fuel-market/mimit-daily-prices/load_daily_sqlserver.py --check
```

When new daily originals are collected, store both unmodified CSVs in separate date-based `raw/vintages/YYYY-MM-DD/` folders; record original bytes/hash and capture time, replay QA and independently certify each source vintage before adding SQL facts. **Never overwrite the already certified originals**. No missing 2026-10/11 daily records may be reconstructed from this single snapshot.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows preserve official daily source probing, alternative official host diagnostics, uploaded-source forensic audit and S09 certification/publication.

The definitions are retained alongside their authoritative data or schema for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
