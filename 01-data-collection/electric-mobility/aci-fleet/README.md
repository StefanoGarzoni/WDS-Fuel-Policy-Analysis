# ACI Italian vehicle fleet

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S06 · Frozen normalized candidate (2026-11-27); real SQL Server test and S09 review pending.** [QA and test contract](NORMALIZATION_REVIEW.md) · [Recovery](gap-recovery/README.md).

| Source | Scope |
| --- | --- |
| [Autoritratto](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/) | Owner stock 2002–2025; user basis 2025 separate; category/fuel, geography, Euro, age, model and technical matrices |
| [Annuario](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/annuario-statistico/) | 20 chapter-3 workbooks, 2007–2026, regional historical fuel observations from 1990 |
| [Open Data](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | Alternative ODS editions 2019–2025; source-native, not additional independent facts |
| Historical ACI | 45 observation years 1921–2011, two sheets; national totals continuous 1978–2025 via overlap; national fuel notes from 1995 |
| ISTAT comparison | Tax-paid vehicles 1926–1984, different definition, separate source ID; no imputation of missing PRA stock |

## Normalized outputs and grain

| Layer | Count / grain |
| --- | --- |
| `aci_source_rows.csv.gz` | 4,194,257 physical rows, 26,801,148 populated/formula cells, 3,969 sheets, 124 workbooks |
| `aci_matrix_rows.csv.gz` | 3,135,931 source-native matrix rows, 15,576,021 positions, 11,338,211 numeric; 2,405 sheets |
| `aci_vehicle_fleet_final.csv` | 30,485 typed core positions (29,927 ACI + 558 ISTAT); 28,978 nonnegative numeric; one negative flagged |
| `aci_sheets.csv` / `aci_snapshots_final.csv` | 3,969 sheet metadata rows / 63 original attachment snapshots |

Source-native matrices preserve coordinates, count headers, context, exact tokens, nullable counts and row residuals. Only the selected core facts have explicitly mapped statistical dimensions. All layers overlap; never add them together. ODS and XLS/XLSX are alternative vintages. No silent zero, territory harmonization or electric/hybrid split. See [discrepancies](DISCREPANCIES.md).

## Reproducibility and SQL

[Acquisition](acquire_aci.py), [source review](ACQUISITION_REVIEW.md), [frozen hashes](processed/sql_candidate_manifest.json), [normalization review](NORMALIZATION_REVIEW.md). Original ZIPs and full exports are local research copies; preserve bytes and attribution. ACI metadata CC BY 3.0 and Open Data CC BY 4.0, historical/third-party rights reviewed separately. Large binary transfer split into seven verified parts; candidate source scripts and detailed QA accompany the final test, then merge into main after reviewing its evidence.

[037](../../database/schema/037_aci_vehicle_fleet.sql) / [038](../../database/schema/038_aci_vehicle_fleet_views.sql), [ER](../../database/ER.md), [source catalog](../../database/source_catalog.csv). Reuse generic `wds.vehicle_fleet` and shared provenance; separate ACI source archive and count-matrix layer. Stock at 31 December, not new registrations or road use. Observation and edition years retained; verified publication dates not available for this corpus, retrospective use only. No permanent DB or SQL execution claimed.

Acquired flow-support files, non-stock international tables, interactive OPV export, image-only 2005 note and additional semantic mappings are outside the current normalized stock scope; no exhaustive claim for all acquired attachments. Earlier source gaps remain documented.
