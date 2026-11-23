# UNSD / UNdata Refinery Capacity — S01–S09 Complete Source Certification

**Status: S09 · Analysis Ready** for the complete source-available original **annual national/area crude petroleum refinery capacity** data published by the **United Nations Statistics Division (UNdata EDATA)**, **1990–2024**, specific 2026-11-23 immutable export vintage.

**Not certified:** the separate **Concawe refinery-map site counts**, installations/locations, individual-site annual capacities, biorefinery counts or actual utilization. The original UNdata source measures **national/area aggregate capacity** in `Metric tons,  thousand`; it is not a plant census and 2024 area coverage is incomplete.

[Successful real SQL Server full-source CI #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831) · [Original deterministic S06 CI #45148238198](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148238198) · [QA source census](processed/source_quality.json) · [SQL evidence](processed/sql_integration_evidence.json) · [original discrepancies](DISCREPANCIES.md).

## Primary source and immutable acquisition

- **Publisher:** United Nations Statistics Division (UNSD), [UNdata Energy Statistics Database](https://data.un.org/legacy/Data.aspx?d=EDATA&f=cmID%3ACR%3BtrID%3A131), not Concawe, Energy Institute or Eurostat.
- **Working complete first-party CSV export URL:** [official UNdata legacy DownloadHandler](https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=cmID%3ACR%3BtrID%3A131&DataMartId=EDATA&Format=csv). The canonical path without `/legacy` returns an HTML migration document, not ZIP.
- **Raw original:** `raw/undata_refinery_capacity_2026-11-23.zip` **19,118 bytes**, SHA-256 `2cbe427064dc46dba5f48d367d41df49cf0c95b5a1f10b7c00e73c3a1b447aa1`; acquisition **2026-11-23 09:31:57 UTC**. [Original acquisition and checksum CI #45147862349](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45147862349).
- **Exact source member:** `UNdata_Export_20261123_093156431.csv` **394,947 bytes**, SHA-256 `fe537c06d04975329601d5953f551d47ef84145e19f45119ddd7009f5cc76555`. [Original source manifest](raw/undata_refinery_capacity_2026-11-23_manifest.json).
- **Original headers:** `Country or Area`, `Commodity - Transaction`, `Year`, `Unit`, `Quantity`, `Quantity Footnotes`, `Quantity Footnotes`. Both identically named source footnote columns remain distinct in the derived rows. Original final note: `1,Estimate`.

## Verified exact original full-source observations

| Quantity | Real original-source / real SQL Server result |
| --- | ---: |
| All original UNdata national/area annual capacity facts | **4,045** |
| Unique exact original country/area labels | **146** |
| All source year labels | **1990–2024** (35 years; individual country/year gaps retained) |
| Originally published source estimated quantities (footnote 1) | **685** |
| Original observed numeric zeros | **10** |
| Original nonnumeric quantities | **0** in this exact vintage |
| Original 2023 capacity rows | **112** |
| Original **2024** capacity rows | **27** (partially reported, not an exhaustive year) |
| Original year-over-year changes on genuine immediately consecutive years | **3,898** |
| SQL source values, units, country-years and both footnote columns compared exactly | **4,045 / 4,045** |
| SQL facts inserted on repeat full-source import | **0** |
| Deliberately corrupted original quantity detected and transaction rolled back | **Yes** |

**No synthetic observations:** dates before 1990, original source country/year gaps, 2024-unpublished areas and years 2025–2026 are not backfilled. The project's earliest collection horizon 1970 is a minimum ambition **subject to authentic publisher availability**. The entire data history available in this UNdata first-party export was preserved, not the 2019–2025 study subset. Numeric `0` is not a missing row. Source estimates are observations with an explicit provenance flag, not confirmed measurements without uncertainty.

**Source semantic restrictions:** “Crude petroleum - refinery capacity”, original unit `Metric tons,  thousand`; **not** monthly production volume or refinery utilization, individual plant counts, or geolocated installed production. This is a time-varying national/area capacity indicator; a country's annual capacity cannot be assumed equal to annual refined output.

## Nine-stage evidence

| Stage | Executed, source-backed certification gate |
| --- | --- |
| **S01–S02** | Rescoped source catalog from unverified Concawe map to complete first-party UNSD/UNdata national refinery capacity. Disclosed loss of individual-site count/biorefinery coverage and distinct scientific measurement. |
| **S03** | Acquired and pinned **original first-party UNdata ZIP** plus original member SHA-256 and full timestamp/URL [manifest](raw/undata_refinery_capacity_2026-11-23_manifest.json); no original bytes rewritten or data scraped from Concawe. |
| **S04** | Profiled **all 4,045 original source country/area-year rows**, 146 source area names, 35 actual years, both original footnote fields, 3 UNdata trailing footer/legend rows, 27 of 2024 area rows; source date/units checked. |
| **S05** | Classified **685** original `Estimate` flags, **10** original source zeros, missing country-year coverage, duplicate source footnote header and legacy Excel/Concawe source mismatch; all original measurements untouched. [Discrepancies](DISCREPANCIES.md). |
| **S06** | [prepare_undata_refinery.py](prepare_undata_refinery.py) replays whole immutable original ZIP, validates SHA of original ZIP and source CSV member, generates [full-year CSV.gz](processed/undata_refinery_capacity_1990_2024_all.csv.gz) and [complete machine-readable QA](processed/source_quality.json). Independent **double byte-identical replay** succeeded [CI #45148238198](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148238198); original tampering regression test passes. |
| **S07** | [Canonical schema 022](../../database/schema/022_undata_refinery_capacity.sql) installed on **real SQL Server 2022**, `wds.refinery_capacity` fact table, natural key original source ID + original area + year, original archive FK, both source note columns, literal amount and separate typed value. All **4,045** original rows inserted and verified. |
| **S08** | [View 023](../../database/schema/023_undata_refinery_capacity_view.sql) preserves all source country-year records and computes only **3,898 genuine contiguous-year** changes (no interpolation). All original strings/units/flags checked from SQL. Complete repeated insertion added **0** new facts; an intentionally changed original amount was detected and rolled back. |
| **S09** | [Real full-source SQL CI #45148800831 succeeded](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831), exact source ZIP/member hash, all original derived files, real SQL 4,045 rows, 146 areas, 685 estimates, 10 genuine zeros, 27 latest-year observations, second load 0, source mutation rollback, machine-readable [SQL evidence](processed/sql_integration_evidence.json), and source/QA/ER/catalog documentation published. |

## Actual SQL design & analyses

- `wds.source_snapshots` retains **the exact original UNdata ZIP SHA-256** and original source URL through `FUEL_MARKET__REFINERY_CAPACITY`; original CSV member SHA retained separately for two-level source traceability.
- `wds.refinery_capacity` ([022 DDL](../../database/schema/022_undata_refinery_capacity.sql)): key `source_id`, `country_or_area_original`, `year`; every row retains its source ZIP SHA, original member SHA, physical CSV row, two original `Quantity Footnotes`, original `Quantity` string and `Metric tons,  thousand` unit. Derived decimal is explicitly separate from original text; do not invent ISO codes/aggregate membership.
- `wds.v_refinery_capacity_observed` ([023 DDL](../../database/schema/023_undata_refinery_capacity_view.sql)): full 4,045 authentic observations and source-aware consecutive-year changes only. Missing source-year rows are absent, **not** imputed to 0. The 27 country observations in 2024 are not inferred as full coverage.
- Real transaction tests performed in **disposable GitHub Actions SQL Server 2022**, **not a deployed permanent/shared WDS SQL Server**.

## Previous-source exclusions and future data

Existing `raw/dashboard_data_EU.xlsx` belongs scientifically to EV charging/TEN-T and **is not refinery data**; existing `raw/refineries_extracted.txt` has unknown first-party provenance and **was not normalized or SQL-loaded**. Both remain untouched for forensic review. Concawe's original 2009–2025 facility map has separate dimensions and extraction permissions and is **not S09** here. Its historical `load_to_sqlserver.py` for `dbo.Refineries` was also never used for this certification.

Later UNSD/UNdata releases must be saved as separately named original ZIP versions with full SHA and genuine year/area/footnote changes reconciled before S09 recertification. For completeness of the original **Concawe facility-level** questions, a separately licensed first-party authorized export is still needed; do not interpret this capacity certificate as fulfilling that different data source.

## Reproduce from repository root

```bash
python -m unittest discover -s 01-data-collection/fuel-market/refinery-capacity -p 'test_undata.py' -v
python 01-data-collection/fuel-market/refinery-capacity/prepare_undata_refinery.py
python 01-data-collection/fuel-market/refinery-capacity/load_undata_sqlserver.py
# Requires explicitly authorized WDS_DB_* DB credentials, ODBC 18 and pyodbc:
python 01-data-collection/fuel-market/refinery-capacity/load_undata_sqlserver.py --apply
python 01-data-collection/fuel-market/refinery-capacity/load_undata_sqlserver.py --check
```
