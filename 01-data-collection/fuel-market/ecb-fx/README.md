# ECB EUR/USD reference rates

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **ecb-fx**

## Source and purpose

- **Official source:** [ECB EUR/USD reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)
- **Original temporal grain:** Business days
- **Role in the study:** Convert oil quotes from USD/barrel to EUR/barrel.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** business date, quoted USD per EUR and calculated EUR per USD.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Check currency quote direction (USD per EUR), no market holidays being imputed, and consistent oil-price date alignment. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Integration

Convert oil quotes from USD/barrel to EUR/barrel. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
