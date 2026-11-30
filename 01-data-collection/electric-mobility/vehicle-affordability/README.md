# IEA vehicle prices and affordability

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S06 · Normalized candidate (2026-11-30); real joint SQL test pending.** [Candidate manifest](processed/sql_candidate_manifest.json) · [Discrepancies](DISCREPANCIES.md) · [Acquisition checkpoint](processed/acquisition_checkpoint.json).

## Sources and scope

| Source | Frozen scope |
| --- | --- |
| [IEA Global EV Data Explorer / Global EV Outlook 2026](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer) | Shared immutable 2026 API CSV and original workbook, indexed by [Global EV Trends](../global-ev-trends/processed/github_archive_manifest.json); 2010–2025, no 2020 prices |
| [IEA Global EV Outlook and companion charts](https://www.iea.org/reports/global-ev-outlook-2026) | Original companion ZIP: 49 verified objects, 33 chart HTML pages, four reports (790 pages), 12 metadata pages; [archive](processed/github_archive_manifest.json) |

Prices are MSRP, not transactions: 2025 USD, VAT/purchase taxes/dealer mark-ups included, subsidies and registration taxes excluded; workbook definition adjusts Chinese electric car prices for the NEV registration tax exemption. Native unit is blank; interpreted price unit derives from workbook definitions. Sample-sales field has no explicit unit definition in the frozen source and is not national registrations.

## Candidate outputs

| Artifact | Rows / scope |
| --- | --- |
| `affordability_annual.csv` | 48,589 physical records: 26,007 CSV, 22,582 XLSX; source/snapshot/physical row locator |
| `affordability_snapshots.csv` | 35 source-specific snapshots: two annual originals and 33 HTML chart pages |
| `affordability_charts.csv` | 33 documents, exact decoded CSV/options attributes and complete chart attributes, title, credits and URL |
| `affordability_chart_cells.csv` | 1,551 positions: 1,431 CSV present positions + 18 absent ragged positions + 102 scalar option components (78 native points, boxplot decomposition) |
| `affordability_qa.json` | Complete chart axis/category inventory, core coverage/quality, workbook definitions, PDF keyword screening |

All 22,582 common price keys match exactly as decimals; 3,425 API-only price-sample sales keys, no duplicate annual keys; 3,226 complete ordered price groups, 199 sales-only groups; 1,238 canonical entries have blank geography. No invented unit/geography. Chart states: 1,346 numeric (88 negative, 134 zero), 159 explicit null, 28 blank, 18 ragged absent. Option point JSON is a structural serialization with numeric tokens retained as strings; the original decoded options attribute is preserved independently. Axis and panel labels remain source-native; no cross-chart harmonization or assumption that all zeros are observations. Three charts contain explicitly marked availability/announcements; future data excluded from historical interpretation. PDF screening identified 136 candidate pages across 790; additional PDF-only statistics remain recovery work, not extracted facts.

Two complete normalization replays produced all five exports byte-identical; prior trend source replay also matched both certified export hashes. Python preflight passed combined 60,285 trend positions + 48,589 affordability positions, no shared physical row locator within the same snapshot. The complete candidate code/exports will be published by the SQL handoff branch; the current manifest pins their bytes.

## SQL reuse decision

Source ID `ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY`. Reuse [043 annual native fact](../../database/schema/043_iea_ev_observations.sql) with the existing source/snapshot registry and independent source ID. Candidate 045 must isolate all trend views from new price facts and preserve their four certified counts and full contents. Two additional reusable chart-native tables proposed, because arbitrary axes, signed values, ragged rows and boxplots cannot fit the annual fact. No new active DDL yet.

Proposed views: `wds.v_iea_affordability_annual` (26,007 canonical entries, XLSX prices + CSV sample-sales), `wds.v_iea_affordability_price_means` (3,072 named-geography means), `wds.v_iea_chart_numeric_positions` (1,346 native positions; not harmonized). SQL test checks full exact readback twice, zero second inserts, trend-view regression, negative/state rollback, signed chart values and cross-source Ember annual comparison without asserting scope equality.

[ER](../../database/ER.md) · [source registry](../../database/source_catalog.csv). No permanent database deployment or S09 claim.

## Replay and preservation

[Acquisition](acquire_iea_affordability.py) · [Native chart profile](profile_iea_affordability_charts.py) · [GitHub archive manifest](processed/github_archive_manifest.json). Original companion archive and shared IEA originals are already recoverable from GitHub. Handoff uses frozen Git paths, pinned prior parser and PyMuPDF 1.26.7; candidate SQL Server 2022 test is disposable. New scripts, DDL, five full exports, test proof and handoff must be retained in the dataset/canonical schema locations. Private repository only; no blanket redistribution permission inferred.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 2/2 previously pinned additional entries verified on 2026-11-30. New candidate entries must extend the archive manifest after SQL review.
