# CIF MED refined-product quotations

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **refined-wholesale**

## Source and purpose

- **Official source:** [CIF MED refined-product quotations](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti)
- **Original temporal grain:** Quarterly reports / referenced quotes
- **Role in the study:** Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** reference period, CIF MED gasoline/diesel benchmark, unit/currency and quotation methodology.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Keep wholesale fuel and crude benchmarks separate; verify historical availability, quotation timing and units. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__REFINED_WHOLESALE` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `dbo.oil_market_prices` — **Candidate table family; no physical DDL** |
| Natural record key | source, quote period and refined product |
| Data fields | reference period, CIF MED gasoline/diesel benchmark, unit/currency and quotation methodology. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `dbo.source_snapshots` |

| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
