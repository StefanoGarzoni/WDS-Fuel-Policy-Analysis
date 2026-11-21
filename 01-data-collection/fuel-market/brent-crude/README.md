# FRED/EIA Brent spot

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **brent-crude**

## Source and purpose

- **Official source:** [FRED/EIA Brent spot](https://fred.stlouisfed.org/series/DCOILBRENTEU)
- **Original temporal grain:** Trading days
- **Role in the study:** Crude oil cost benchmark in USD/barrel; test lead/lag effects.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** trading date, Brent spot quotation, USD/barrel and missing-market-day markers.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Check original USD/barrel unit, missing trading days, and whether oil quotes are available at the model forecast origin. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__BRENT_CRUDE` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.oil_market_prices` — **Candidate table family; no physical DDL** |
| Natural record key | source, quote date and commodity |
| Data fields | trading date, Brent spot quotation, USD/barrel and missing-market-day markers. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Crude oil cost benchmark in USD/barrel; test lead/lag effects. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
