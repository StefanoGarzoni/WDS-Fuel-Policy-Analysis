# Retail distribution margins

[Project](../../../README.md) → [Phase 01](../../README.md) → [Category 1](../README.md)

**S09 · Analysis Ready (2026-11-26): 5,809 original source cells.** [Certificate](CERTIFICATION.md) · [Discrepancies](DISCREPANCIES.md). Source ID: `FUEL_MARKET__RETAIL_MARGINS`.

## Source and purpose

Distribution cost/margin proxies, not actual distributor net profit or refinery crack spread. Separate theoretical gross distribution margin, industrial residual, and margins net of biofuel costs.

| Publisher / actual contents | Certified coverage | Cells |
| --- | --- | ---: |
| [MIMIT quarterly](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) and FIGISC base | MIMIT Jan 2022–Oct 2026; FIGISC served/self annual 2000–2023 + partial 2024 | 1,157 |
| [FIGISC national historical reports](https://www.figisc.it/blog/2024/06/23/andamento-greggio-raffinati-e-prezzi-italia-mase-dati-mensili-2000-2024/) | Gross margin monthly Jan 2000–May 2024; annual industrial residual 1996–2025 | 754 |
| [MIMIT monthly dashboards](https://garanteprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-carburanti) | 22 recovered vintages, Jan 2022–Dec 2025 | 1,594 |
| [FIGISC network statistics](https://www.figisc.it/blog/2026/01/11/statistiche-margini-lordi-di-rete-gennaio-dicembre-2025-storico-2015-2025/) | 2015–2025 annual, monthly/partial 2024 and 2025, product/service/network/brand | 2,304 |
| Total | Source cells, not unique time periods | 5,809 |

## Files and coverage decisions

| File | Role |
| --- | --- |
| [Base export](processed/margin_observations.csv.gz) | 1,157 certified base cells |
| [Recovery export](processed/margin_recovery_observations.csv.gz) | 4,652 certified recovery cells, 26 SQL columns |
| [Original base Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124) | Shared immutable original PDFs |
| [Recovery archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) | Exact original ZIP in seven verified Git parts |
| [Recovery workspace](../gap-recovery/README.md) | Shared acquisition, validation, code and evidence |

Early quarterly glossary reverses subtraction wording: preserve positive printed component, do not silently recalculate. FIGISC Jan 2002 petrol arithmetic residual 0.14 EUR/klt remains flagged. Brand/service dimensions, partial years and publication vintages remain distinct. No pre-2000 monthly or pre-1996 annual equivalent Italian series established. [Detailed decisions](DISCREPANCIES.md).

## SQL mapping & provenance

| Contract | Mapping |
| --- | --- |
| Base | [DDL 026](../../database/schema/026_reported_fuel_market_observations.sql), [views 027](../../database/schema/027_reported_fuel_market_views.sql) |
| Recovery | [DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql), [views 029](../../database/schema/029_reported_fuel_market_recovery_views.sql) |
| Key and lineage | SHA-256 observation ID; original PDF, page, cell locator and source ID; composite FK to `wds.source_snapshots` |
| Semantic dimensions | Series, product, market, service, period/frequency, original label/value, unit; recovery also preserves original unit, archive hash, network, basis, delivery basis and vintage |
| Integration | Exact EUR/klt → EUR/L only; no inferred FX/density conversion, no arbitrary first-wins across vintages |
| Database | Real isolated SQL Server 2022 verified, no permanent deployment; [ER](../../database/ER.md) |

Load base and recovery once each. The recovery workspace's intermediate exports are evidence/runner inputs, not additional facts. Unified series view returns NULL agreed value for conflicting comparable observations.

## Normalization review — 2026-11-25

Base original scope: [source audit](../refined-wholesale/SOURCE_HANDOFF_AUDIT_20261124.md), [original manifest](../refined-wholesale/processed/source_manifest.json), [QA](../refined-wholesale/processed/extraction_qa.json), [base SQL proof](../refined-wholesale/processed/sql_integration_evidence.json). Printed source cells only; unlabeled or ambiguous chart points are excluded, not estimated.

## Reproducibility and outputs

[Base extractor](../refined-wholesale/extract_cif.py) · [tests](../refined-wholesale/test_cif_pipeline.py) · [recovery extraction, routing and QA](../gap-recovery/README.md).

### Owner-side final execution (no hosted Actions)

[Base SQL runner](../refined-wholesale/run_cif_sql_local.py) and [combined SQL runner](../gap-recovery/run_gap_sql_local.py) were executed successfully. See [combined proof](../gap-recovery/recovery_20261125/sql_integration_evidence.json) and [independent review](../gap-recovery/recovery_20261125/s09_review.json). No new hosted Actions required.

[Previous detailed documentation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/06ed63609abdd705f6b49390b2ffd18dbede77ae/01-data-collection/fuel-market/retail-margins/README.md) (historical states; not current status).
