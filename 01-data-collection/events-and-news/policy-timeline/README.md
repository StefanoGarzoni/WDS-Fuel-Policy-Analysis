# Normattiva/Gazzetta policy event ledger

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **policy-timeline**

## Source and purpose

- **Official source:** [Normattiva/Gazzetta policy event ledger](https://www.normattiva.it/)
- **Original temporal grain:** Event-based
- **Role in the study:** Verified primary legal event dates, scopes and amendments.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** event ID, legal source, jurisdiction, scope, announcement, enactment, effective date.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Integration

Verified primary legal event dates, scopes and amendments. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
