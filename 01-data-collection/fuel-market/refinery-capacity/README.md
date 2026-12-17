# Crude Petroleum Refinery Capacity — United Nations Statistics Division

**Status: S09 · Analysis Ready for the complete first-party UNdata EDATA national/area annual capacity series, 1990–2024, vintage captured 2026-11-23.** [Full S01–S09 certificate](CERTIFICATION.md) · [successful original-source SQL Server 2022 CI #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831).

[Project](../../../README.md) → [Data Collection](../../README.md) → [Fuel Market](../README.md) → **refinery-capacity**.

## Real first-party source and exact scientific measurement

- **Original publisher:** United Nations Statistics Division (UNSD), [UNdata Energy Statistics Database](https://data.un.org/legacy/Data.aspx?d=EDATA&f=cmID%3ACR%3BtrID%3A131).
- **Exact full official export:** [UNdata legacy DownloadHandler ZIP](https://data.un.org/legacy/Handlers/DownloadHandler.ashx?DataFilter=cmID%3ACR%3BtrID%3A131&DataMartId=EDATA&Format=csv); the non-legacy path returns a migration HTML page, not an original CSV/ZIP.
- **Source variable:** `Crude petroleum - refinery capacity`. **Original unit literal:** `Metric tons,  thousand` (thousand metric tonnes). **Grain:** original named `Country or Area` × original `Year`; the published annual capacity figure, not realized output/throughput.
- **Complete source-export years:** **1990 through 2024**, with **2024 available for just 27 areas**. Different countries/areas have distinct date ranges. The project-wide 1970 lower boundary applies only where the provider publishes data. Do **not** infer any 1970–1989, unavailable 2024 country, or 2025–2026 observation.
- **Scope of S09:** all **4,045** genuine source-export national/area annual refinery-capacity records. **Not certified:** counts of individual refineries, plant site coordinates, biorefineries, specific refinery capacities, utilization rates or the separate Concawe map. This source was selected because the Concawe original cannot be legally/technically verified from the preexisting files.

## Frozen original evidence

| Immutable original component | Source fingerprint and actual contents |
| --- | --- |
| [raw/undata_refinery_capacity_2026-11-23.zip](raw/undata_refinery_capacity_2026-11-23.zip) | Complete first-party UNdata ZIP, **19,118 bytes**, SHA-256 `2cbe427064dc46dba5f48d367d41df49cf0c95b5a1f10b7c00e73c3a1b447aa1` |
| Original contained `UNdata_Export_20261123_093156431.csv` | **394,947 original bytes**, SHA-256 `fe537c06d04975329601d5953f551d47ef84145e19f45119ddd7009f5cc76555` |
| [raw/undata_refinery_capacity_2026-11-23_manifest.json](raw/undata_refinery_capacity_2026-11-23_manifest.json) | Exact primary government source URL, retrieval UTC time, original ZIP/member names, byte sizes, hashes, available source years |
| [UNdata reuse terms](https://data.un.org/Host.aspx?Content=UNdataUse) | Cite UNdata/UNSD as original publisher; do not attribute these data to Concawe or Energy Institute |

The original CSV explicitly contains **two** identically named `Quantity Footnotes` columns, an empty row and a footer mapping footnote **1 → Estimate**. The parser preserves both footnote fields in separate labeled columns without overwriting either.

## Complete historical source QA

| Original source property | Verified |
| --- | ---: |
| Observations in original full export and SQL | **4,045 / 4,045** |
| Original country/area strings | **146** |
| Year labels covered | **35**, 1990–2024 |
| Published numerical values | **4,045** |
| Published numerical zeros | **10** |
| Published `Estimate` footnote flags | **685** |
| Published 2023 area observations | **112** |
| Published 2024 area observations | **27** |
| Sequential-year changes valid for calculation | **3,898** |
| Full SQL read-back unequal to original | **0** |
| Repeated full SQL import, new rows | **0** |

**Missing country–year combinations are absent observations, not numeric zero.** The 685 source estimates remain identifiable from the original two footnote columns. The original exact quantity text and unit are retained; the typed SQL quantity is separately labeled as a derived numeric representation. No national/area names were silently mapped to invented ISO country codes or combined into regional aggregates.

## Actual files and reproducible pipeline

| Artifact | Description |
| --- | --- |
| [prepare_undata_refinery.py](prepare_undata_refinery.py) | Validate both original source SHA-256 fingerprints, first-party column layout, all 4,045 data records, 35 source years and 3 original footer rows |
| [processed/undata_refinery_capacity_1990_2024_all.csv.gz](processed/undata_refinery_capacity_1990_2024_all.csv.gz) | Exact original area/year, quantity text, unit, two note fields, source row/member/ZIP SHA and source-estimate flag |
| [processed/source_quality.json](processed/source_quality.json) | Original full-source country/year counts, estimate/zero census, source metadata and all original column/footer checks |
| [load_undata_sqlserver.py](load_undata_sqlserver.py) | Original raw-to-normalized byte replay, transactional source-linked SQL Server loading, every value checked, safe idempotency |
| [test_undata.py](test_undata.py) | Real original-source regression, original archive and member fingerprints, 2024 coverage, duplicate footnote fields, tamper rejection |
| [processed/sql_integration_evidence.json](processed/sql_integration_evidence.json) | Original SQL row counts and values, 685 estimates, 10 zeros, source SHA FK, second load, source mutation/rollback |
| [DISCREPANCIES.md](DISCREPANCIES.md) | All provider limits, previous wrong/unverifiable raw data, missing areas, estimates, original footer and export URL |
| [CERTIFICATION.md](CERTIFICATION.md) | Exact S01–S09 provenance and real SQL evidence |

**Full original-source repeat:** [UNSD source normalization CI #45148238198](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148238198), two byte-identical normalizations from the same primary UNdata ZIP. **Real SQL Server:** [CI #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831).

## Database contract and source-safe analysis

- Original source identity `FUEL_MARKET__REFINERY_CAPACITY`, [canonical source catalog](../../database/source_catalog.csv); raw ZIP SHA FK retained through `wds.source_snapshots`.
- [DDL 022](../../database/schema/022_undata_refinery_capacity.sql): physical `wds.refinery_capacity`, natural source + **exact original country/area string** + year; separate original quantity string, decimal typed value, original unit and duplicated original footnote fields, original row and member SHA.
- [View 023](../../database/schema/023_undata_refinery_capacity_view.sql): `wds.v_refinery_capacity_observed` retains all 4,045 published source observations. Year-on-year changes only when previous *actual* source year is immediately preceding, without invented missing years.
- Real SQL Server 2022 integration certified all 4,045 records/source fields/flags, **3,898** consecutive-year numeric differences, **zero new records** on complete reimport and a successful deliberately mutated quantity detection/rollback. **No permanent/shared WDS database was deployed**, only isolated disposable CI SQL Server.

### Excluded previous artifacts (untouched and not evidence)

- `raw/dashboard_data_EU.xlsx` actually contains **EV charging and TEN-T** worksheets, not refinery capacity; retained for audit, should eventually be moved to the appropriate Electric Mobility source following separate provenance verification.
- `raw/refineries_extracted.txt` is an unverified former Concawe extraction with unknown original source/file hash and a malformed `undefined` block. It is **not** the source of any UNdata certified row.
- `load_to_sqlserver.py` is a historical unverified parser targeting `dbo.Refineries`, **not used** to certify the canonical `wds.refinery_capacity`.

The [Concawe map](https://www.concawe.eu/refineries-map/) has distinct measures (refinery site counts, capacities, biorefineries) and [terms](https://www.concawe.eu/terms-of-use/) restricting automated extraction; an authorized original dataset is required to certify those measures. They are not silently substituted with the UNdata national series.

## Reproduction (repository root)

```bash
python -m unittest discover -s 01-data-collection/fuel-market/refinery-capacity -p 'test_undata.py' -v
python 01-data-collection/fuel-market/refinery-capacity/prepare_undata_refinery.py
python 01-data-collection/fuel-market/refinery-capacity/load_undata_sqlserver.py
# SQL only on authorized DB with ODBC Driver 18, pyodbc and WDS_DB_*:
python 01-data-collection/fuel-market/refinery-capacity/load_undata_sqlserver.py --apply
python 01-data-collection/fuel-market/refinery-capacity/load_undata_sqlserver.py --check
```

A future UNdata export with revised country-years or 2025 data must be downloaded and preserved as a **new vintage** with independent ZIP/member SHA-256 fingerprints and recertified, not overwritten into the 2026-11-23 source.

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows preserve the refinery workbook/source audit, UNdata original acquisition, normalization and S09 certification/publication.

The definitions are retained alongside their authoritative data or schema for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
