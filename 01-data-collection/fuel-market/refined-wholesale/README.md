# Refined wholesale — published petroleum-product quotations

[Project](../../../README.md) → [Phase 01](../../README.md) → [Category 1](../README.md)

**S09 · Analysis Ready (2026-11-26): 8,213 original source cells.** [Certificate](CERTIFICATION.md) · [Discrepancies](DISCREPANCIES.md). Source ID: `FUEL_MARKET__REFINED_WHOLESALE`.

## Source and purpose

Wholesale refined-product price inputs distinct from crude Brent. Source reports are not a primary commercial daily quote feed.

| Publisher / actual contents | Coverage (certified scopes) | Cells |
| --- | --- | ---: |
| Base MIMIT and FIGISC reports | MIMIT monthly observations Jan 2022–Oct 2026; FIGISC annual 2000–2023 + partial 2024; regional monthly Jan 2011–Oct 2026 | 2,718 |
| [FIGISC national historical reports](https://www.figisc.it/blog/2024/06/23/andamento-greggio-raffinati-e-prezzi-italia-mase-dati-mensili-2000-2024/) | Monthly Jan 2000–May 2024; annual 1996–2025 | 2,262 |
| [MIMIT monthly dashboards](https://garanteprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-carburanti) | 22 recovered report vintages, observations Jan 2022–Dec 2025 | 1,594 |
| [IEA report archives](https://www.iea.org/reports/oil-market-report-2001-archives) | Distinct Mediterranean FOB spot and summary series, annual 1997–2000, other monthly/quarterly periods through Nov 2011 | 1,091 |
| [OPEC historical reports](https://www.opec.org/assets/assetdb/momr-june-2006.pdf) | Distinct Mediterranean monthly quotes May 2004–Nov 2011, grade and delivery basis preserved | 548 |
| Total | Source cells, not unique time periods | 8,213 |

Primary [MIMIT quarterly publications](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti); annual [1996–2022](https://www.figisc.it/blog/2023/01/08/quotazioni-e-prezzi-italia-ministero-medie-annuali-1996-2022/) and [1997–2025](https://www.figisc.it/blog/2026/01/11/prezzi-medi-italia-del-mase-annualita-dal-1997-al-2025/) FIGISC reports. Full source inventory and actual table content in [recovery audit](../gap-recovery/RECOVERY_HANDOFF_REVIEW_20261125.md).

## Files and coverage decisions

| File | Role |
| --- | --- |
| [Base export](processed/wholesale_observations.csv.gz) | 2,718 certified base cells |
| [Recovery export](processed/wholesale_recovery_observations.csv.gz) | 5,495 certified recovery cells, 26 SQL columns |
| [Original base Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124) | Immutable originals |
| [Recovery archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) | Exact original ZIP in seven verified Git parts |
| [Recovery workspace](../gap-recovery/README.md) | Source URLs, validation, discrepancies and code |

FIGISC 2025 report cover says 1998–2025 but actual table starts in 1997. The base annual diesel $/LT header was corroborated as EUR/L by matching published cells. Retain source wording and distinct USD/t, USD/bbl and EUR/L units. IEA FOB and different OPEC grades are not equivalent to CIF MED. Two missing MIMIT publication vintages remain; no directly equivalent Italian annual pre-1996/monthly pre-2000 series established. [Detailed decisions](DISCREPANCIES.md).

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

## Source acquisition audit — 2026-11-24

[Base handoff](SOURCE_HANDOFF_AUDIT_20261124.md) records the original acquisition; [historical recovery search](../gap-recovery/HISTORICAL_GAP_RECOVERY_20261125.md) and [completion audit](../gap-recovery/EXTRACTION_COMPLETION_20261126.md) record the later expansion. [Previous detailed documentation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/06ed63609abdd705f6b49390b2ffd18dbede77ae/01-data-collection/fuel-market/refined-wholesale/README.md) (historical states; not current status).
