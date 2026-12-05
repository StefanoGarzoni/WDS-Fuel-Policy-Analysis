# IEA vehicle prices and affordability

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S09 · Analysis Ready for defined native annual and chart scopes (2026-11-30).** [Certification](CERTIFICATION.md). [Candidate manifest](processed/sql_candidate_manifest.json) · [Discrepancies](DISCREPANCIES.md) · [Acquisition checkpoint](processed/acquisition_checkpoint.json).

## Sources and scope

| Source | Frozen scope |
| --- | --- |
| [IEA Global EV Data Explorer / Global EV Outlook 2026](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer) | Shared immutable 2026 API CSV and original workbook, indexed by [Global EV Trends](../global-ev-trends/processed/github_archive_manifest.json); 2010–2025, no 2020 prices |
| [IEA Global EV Outlook and companion charts](https://www.iea.org/reports/global-ev-outlook-2026) | Original companion ZIP: 49 verified objects, 33 chart HTML pages, four reports (790 pages), 12 metadata pages; [archive](processed/github_archive_manifest.json) |

Prices are MSRP, not transactions: 2025 USD, VAT/purchase taxes/dealer mark-ups included, subsidies and registration taxes excluded; workbook definition adjusts Chinese electric car prices for the NEV registration tax exemption. Native unit is blank; interpreted price unit derives from workbook definitions. Sample-sales field has no explicit unit definition in the frozen source and is not national registrations.

## Frozen outputs

| Artifact | Rows / scope |
| --- | --- |
| `affordability_annual.csv` | 48,589 physical records: 26,007 CSV, 22,582 XLSX; source/snapshot/physical row locator |
| `affordability_snapshots.csv` | 35 source-specific snapshots: two annual originals and 33 HTML chart pages |
| `affordability_charts.csv` | 33 documents, exact decoded CSV/options attributes and complete chart attributes, title, credits and URL |
| `affordability_chart_cells.csv` | 1,551 positions: 1,431 CSV present positions + 18 absent ragged positions + 102 scalar option components (78 native points, boxplot decomposition) |
| `affordability_qa.json` | Complete chart axis/category inventory, core coverage/quality, workbook definitions, PDF keyword screening |

All 22,582 common price keys match exactly as decimals; 3,425 API-only price-sample sales keys, no duplicate annual keys; 3,226 complete ordered price groups, 199 sales-only groups; 1,238 canonical entries have blank geography. No invented unit/geography. Chart states: 1,346 numeric (88 negative, 134 zero), 159 explicit null, 28 blank, 18 ragged absent. Option point JSON is a structural serialization with numeric tokens retained as strings; the original decoded options attribute is preserved independently. Axis and panel labels remain source-native; no cross-chart harmonization or assumption that all zeros are observations. Three charts contain explicitly marked availability/announcements; future data excluded from historical interpretation. PDF screening identified 136 candidate pages across 790; additional PDF-only statistics remain recovery work, not extracted facts.

Two complete normalization replays produced all five exports byte-identical; prior trend source replay also matched both certified export hashes. Python preflight passed combined 60,285 trend positions + 48,589 affordability positions, no shared physical row locator within the same snapshot. The complete code and exports are versioned in [artifact manifest](processed/s06_artifact_manifest.json); independent replay repeated after the owner SQL run matched all five frozen hashes.

## SQL reuse decision

Source ID `ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY`. Reuse [043 annual native fact](../../database/schema/043_iea_ev_observations.sql) with the existing source/snapshot registry and independent source ID. [045](../../database/schema/045_iea_affordability.sql) isolates trend views from price facts; their full contents and counts remained identical in real SQL. Two additional chart-native tables preserve arbitrary axes, signed values, ragged rows and boxplots that cannot fit the annual fact.

Verified views: `wds.v_iea_affordability_annual` (26,007 canonical entries, XLSX prices + CSV sample-sales), `wds.v_iea_affordability_price_means` (3,072 named-geography means), `wds.v_iea_chart_numeric_positions` (1,346 native positions; not harmonized). Real SQL test passed exact readback twice, zero second inserts, trend-view regression, negative/state rollback, signed chart values and 12 cross-source Ember annual comparisons without asserting scope equality. [Evidence](processed/sql_integration_evidence.json) · [Review](processed/s09_review.json).

[ER](../../database/ER.md) · [source registry](../../database/source_catalog.csv). No permanent database deployment; S09 covers only the defined frozen scope.

## Replay and preservation

[Acquisition](acquire_iea_affordability.py) · [Native chart profile](profile_iea_affordability_charts.py) · [GitHub archive manifest](processed/github_archive_manifest.json). Original companion archive and shared IEA originals are already recoverable from GitHub. Handoff uses frozen Git paths, pinned prior parser and PyMuPDF 1.26.7; SQL Server 2022 test is disposable. Scripts, DDL, five full exports, proof and handoff are retained in the dataset/canonical schema locations. Private repository only; no blanket redistribution permission inferred.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 2/2 previously pinned additional entries verified on 2026-11-30. The [S06/S09 artifact extension](processed/s06_artifact_manifest.json) pins 15 additional files (including the contract and attributes). These are separate from the previously closed 58-entry archive checkpoint; independent reviewer recomputed 13 blob identities locally. Owner loaded the frozen inputs from GitHub; fresh retrieval of the new commit remains part of final category audit.

### Reproduce from the repository

From a clean checkout of a certified commit, install [requirements](requirements-affordability.txt), Python 3.11+, ODBC 18 and Linux Docker. Copy the two shared annual input files from `../global-ev-trends/raw/` and the companion ZIP from `raw/` to one new input folder. Run `python normalize_affordability.py --inputs <inputs> --trend-dir ../global-ev-trends --out <new-output>`. For real joint validation, run `python run_affordability_sql_local.py --data <new-output> --trend ../global-ev-trends/processed --contract processed/sql_candidate_manifest.json --repo <repo-root> --ddl ../../database/schema/045_iea_affordability.sql --evidence <new-proof.json>`. `--preflight-only` skips Docker. The [historical handoff](replay/history/handoffs/WDS_IEA_AFFORDABILITY_S06_SQL_HANDOFF.zip) pins the earlier base and is archival, not a current-main command. No secret or local-only data dependency.

Global EV Trends supplementary 065 joint SQL regression confirms all existing affordability annual/chart views unchanged. Eight cross-category chart references retained separately; review during affordability recovery without double counting. [Trends certificate](../global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md).

**Post-S09 P01–P04 staged:** [review](gap-recovery/POST_S09_REVIEW_20261202.md). Targeted 2020 and focus-country gaps, TCO/payback, model and operating-cost evidence, official 2026 corrigenda; existing 043/045/065 unchanged.

**Current post-S09 P05 candidate:** [cumulative review](gap-recovery/CUMULATIVE_CANDIDATE_20261202.md), 985 new source-native positions, 20 snapshots, 624 shared 065 references. Four focus-country TCO pairs, selected 2020/2021 report claims, 2026 corrigendum evidence. No MSRP imputation; real SQL and P07 pending.

**Current post-S09 status: P07 closed (selected scope).** [Certificate](gap-recovery/CERTIFICATION_POST_S09.md). 985 additive positions, 51,125 physically stored affordability positions, 624 shared references, 20 new snapshots, 066 certified. Earlier candidate statuses historical.

**Persistent integration (2026-12-05):** B03E1 PASS, baseline and 066 supplement replayed exactly; 624 shared 065 references preserved without copies. [Evidence review](../../database/b03e1_review_20261205.json). Final B04–B06 remain open.
