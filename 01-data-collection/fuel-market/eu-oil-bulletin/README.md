# EU Weekly Oil Bulletin

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **eu-oil-bulletin**

## Source and purpose

- **Official source:** [EU Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en)
- **Original temporal grain:** Weekly; since 2005
- **Role in the study:** Comparable EU prices with/without tax, limited DE/FR/ES benchmark.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, reporting week, petrol/diesel grade, price including/excluding taxes.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Align reporting weeks, country/fuel grades, tax-inclusive vs tax-exclusive prices, and convert original units consistently. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__EU_OIL_BULLETIN` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `dbo.fuel_prices` — **Candidate table family; no physical DDL** |
| Natural record key | source, country, reporting week, fuel grade and price basis |
| Data fields | country, reporting week, petrol/diesel grade, price including/excluding taxes. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `dbo.source_snapshots` |

| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Comparable EU prices with/without tax, limited DE/FR/ES benchmark. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
