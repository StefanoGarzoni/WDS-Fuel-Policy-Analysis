# EAFO charging infrastructure

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S06 · Frozen normalized candidate (2026-11-27); real SQL pending.** [Acquisition](ACQUISITION_REVIEW.md) · [QA](NORMALIZATION_REVIEW.md) · [Recovery](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

| Source / family | Coverage |
| --- | --- |
| [EAFO road infrastructure](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road) | 33 countries + EU27; annual legacy 2012–2019, quarterly AFIR 2020 Q1–2026 Q4 (partial/latest), annual AC/DC power classes 2020–2026 |
| Hydrogen, CNG/LNG, LPG and vehicles per point | 34 areas; source-specific annual coverage and blanks |
| HDV | 20/34 area CSVs, 2026 quarters; 14 unavailable (HTTP 404) |
| [AFIR tracker](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/target-tracker) | 27/27 member states; target values and attainment percentage, scale of Target kW unverified, not actual installed power |
| [Comparison](https://alternative-fuels-observatory.ec.europa.eu/node/40) / extended area | 11 extended-area table CSVs + four map CSVs; reference-date conflicts retained, 11 other-graphs URLs unavailable |

## Outputs and grain

470 document occurrences / 436 distinct byte hashes; 11,583 value positions (8,866 numeric, 2,717 blanks). 10,527 infrastructure positions and 1,056 companion fleet/registration positions separated. Physical key (source, document, CSV row, column); original headers, tokens, geography, source period, frequency, metric, unit, regime and quality flag preserved. URL plus file SHA differentiates identical empty documents for different countries. Source files and normalized exports remain local; exact hashes in [manifest](processed/sql_candidate_manifest.json). No redistribution rights assumed.

[normalize_eafo.py](normalize_eafo.py) replays both immutable ZIPs; standard Python 3.11+. [run_eafo_sql_local.py](run_eafo_sql_local.py) regenerates and hash-checks both CSVs, then tests all records twice on disposable SQL Server 2022 Developer (Docker Linux and ODBC 18). `--preflight-only` skips SQL. No further web acquisition required for this defined candidate.

SQL: [039](../../database/schema/039_charging_infrastructure.sql) / [040](../../database/schema/040_charging_infrastructure_views.sql), [ER](../../database/ER.md), [registry](../../database/source_catalog.csv). Shared provenance → document occurrence → reusable infrastructure facts or separate EAFO companion facts. Quarterly view uses AC/DC only, retains document vintage and quality flag, returns NULL total if either count missing. Never sum targets, map totals, overlapping power classes or legacy/AFIR series together.

## Limits

25 original URLs returned 404 twice; EU27 tracker page had no CSV config. No inference of zero. Monthly historical CSV and independently verified release dates not acquired; current 2026 Q4 is partial, not final December. Comparison/map dates require review. All 27 Target kW values are preserved but scale is unresolved, excluded from actual power analysis. No permanent DB or real SQL verification yet.
