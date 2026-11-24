# MIMIT theoretical gross distribution margin

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **retail-margins**

## Source and purpose

- **Official source:** [MIMIT theoretical gross distribution margin](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti)
- **Original temporal grain:** Quarterly reports
- **Role in the study:** Assess retail margin proxy relative to CIF MED and ex-tax pump price.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** reference period, fuel type, pump price excluding taxes, wholesale reference, theoretical margin.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Check the stated formula, compare wholesale and net retail price units, and do not confuse gross margin with net profit. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__RETAIL_MARGINS` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.fuel_margins` — **Candidate table family; no physical DDL** |
| Natural record key | source, period, fuel and margin basis |
| Data fields | reference period, fuel type, pump price excluding taxes, wholesale reference, theoretical margin. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Assess retail margin proxy relative to CIF MED and ex-tax pump price. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Shared source acquisition — 2026-11-24

The [CIF MED source collection audit](../refined-wholesale/README.md#source-acquisition-audit--2026-11-24-s02-original-byte-handoff-pending) also collects the MIMIT national component dashboards and supplementary FIGISC reports relevant to this dataset. Do not download the same original files twice or confuse benchmark quotes, gross theoretical distribution margin, refinery margins and actual distributor profits. MIMIT monthly dashboard methodology defines theoretical distribution as net-of-tax pump price minus the refined-product quote. Preserve the explicitly printed reported margin separately from any derived residual; independently verify component arithmetic with the published rounding precision. S02 remains until original source bytes are acquired and verified; normalization and genuine SQL verification are subsequent gates. University authorization for academic use is owner-reported and collection proceeds for the private academic project.

[First shared handoff review (2026-11-24)](../refined-wholesale/SOURCE_HANDOFF_AUDIT_20261124.md) confirms all quarterly report pairs, annual FIGISC served/self gross margin tables and retrospective MIMIT monthly chart labels. Distinguish gross distribution from refinery margin and resolve the earlier quarterly glossary subtraction-order discrepancy against reported values. S02 unchanged.
