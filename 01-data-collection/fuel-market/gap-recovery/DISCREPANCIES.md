# Gap Recovery — discrepancy and outstanding work register

This register supplements the original dataset-specific discrepancy files. See [handoff audit](RECOVERY_HANDOFF_REVIEW_20261125.md) for exact URLs, pages and evidence.

| ID | Evidence / discrepancy | Resolution or next action | State |
| --- | --- | --- | --- |
| GAP-01 | 22/24 missing MIMIT vintages recovered via archive replay; Jan and Jun 2024 missing | Preserve archive provenance; validate actual printed labels and overlaps; do not infer missing observations from missing PDFs | Partial recovery |
| GAP-02 | Two FIGISC plugin endpoints had returned 500 | Both original attachments recovered through direct paths; extract actual rows, not title claims | Recovered |
| GAP-03 | Annual 2025 edition front cover says 1998–2025, tables include 1997 | Use table years; preserve discrepancy in audit | Resolved for candidate extraction |
| GAP-04 | EUR/klt versus EUR/L | Exact divide by 1,000; retain original text/unit and conversion | Validated in candidate extraction; SQL passed |
| GAP-05 | Petrol Jan 2002 residual 0.14 EUR/klt | Preserve all printed numbers; flag arithmetic anomaly, no silent correction | Documented |
| GAP-06 | FIGISC network service and biofuel-cost definitions | Distinct network, service and basis; do not treat as net profit | Extracted; schema prepared, SQL passed |
| GAP-07 | IEA 1990–2000 guessed archive URLs return 404; 2001–2011 acquired | Do not infer nonexistence; review actual issue dates, FOB basis and product grades | Partial recovery |
| GAP-08 | OPEC Apr 2004, Apr 2005 and Jan 2008 missing report candidates | Check overlap from adjacent reports, preserve original month and grade | Open |
| GAP-09 | Pre-1996 directly equivalent annual and pre-2000 monthly Italian series not established | Keep open; no invented data or conflation of other benchmarks | Open |
| GAP-10 | Release create HTTP 504/500 and graphical upload failed | Exact original ZIP retained via seven Git blobs in pinned dedicated archive branch; fresh clone and independent manifest/blob verification passed | Resolved (archive retention PASS) |
| GAP-11 | 10,147 recovered observations required additive SQL proof | Real combined SQL import, full-field, lineage, view and rollback checks passed; source-specific exports routed and certified | Resolved (S09) |

## Alternative original archive retention (2026-11-25)

**Retention PASS (2026-11-25).** [Pinned original archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) at `9cdd2804edeac8c4aa2e7a49238c847a6254ae41`, branch `archive/cif-med-gap-recovery-20261125`. All seven binary parts (228,289,667 bytes total) are present. Original SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Owner's actual fresh remote clone verified every part and full concatenated archive; independently recomputed SHA-256 of all seven slices of the supplied original ZIP matched the remote manifest and all seven Git blob IDs matched the live remote tree. [Machine-readable retention evidence](recovery_20261125/archive_retention_evidence.json). The original Release attempt failed and was superseded; no Release asset is claimed. No merge of archival branch, no force push, no LFS.

## Recovered corpus extraction — 2026-11-26

[Extraction completion and discrepancies](EXTRACTION_COMPLETION_20261126.md): 10,147 candidate original printed cells (5,495 quotes + 4,652 margins), including 3,016 prior national FIGISC cells and 7,131 newly extracted MIMIT/network/IEA/OPEC cells. 127 contributing PDFs, 153 source-ID/PDF snapshots; double replay identical; 0 layout errors. 182 nonapplicable/unverified records and 36 conflicting groups retained in QA. Additive S09 subsequently passed. Real SQL integration and final source routing completed.

## Additive SQL integration — prepared 2026-11-26

The offline source preflight passed for **10,147 recovered original cells**, 153 source-ID/PDF snapshots, 4,582 semantic groups, 36 conflicting groups and 2,348 exact same-report quote/margin pairs. All 189 archive checksums and the three candidate-export hashes passed; no PDF SHA overlaps the frozen base archive. See [offline evidence](recovery_20261125/recovery_sql_preflight.json). This is not real SQL execution.

[DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) adds `wds.reported_fuel_market_recovery_observations` without editing the certified 026 table; [DDL 029](../../database/schema/029_reported_fuel_market_recovery_views.sql) defines the unified original observation, exact semantic-group and same-report component views. Preserve original units, archive and PDF hashes, page/locator, network, basis, delivery and publication vintage. An agreed value exists only when all comparable originals agree; conflicts remain visible. Original base unit is NULL in the unified projection where it was not independently recorded. No persistent database is deployed.

[Local runner](run_gap_sql_local.py) revalidates both original ZIPs and all processed exports, creates an isolated SQL Server 2022 Developer container, checks all 14,022 rows (3,875 frozen + 10,147 recovery), 202 snapshots, exact group/join views, twice-imported full fields, zero second-load inserts and mutation rollback; writes `WDS_CIF_GAP_SQL_EVIDENCE.json` in the owner's home. Actual execution and independent review remain required before additive S09 and final source-specific routing. No GitHub Actions.

## Real SQL execution correction — 2026-11-26

Owner-run recovery and combined preflight passed (10,147 recovery rows, 14,022 combined rows, 6,566 combined groups, 36 conflicting groups). Initial SQL execution stopped during DDL with SQL Server error 468 (`Latin1_General_100_BIN2` versus `SQL_Latin1_General_CP1_CI_AS`). Static review identifies the column-to-column `original_unit=unit` comparison in migration 028: `unit` used explicit binary collation but `original_unit` inherited the database default. Patch aligns both columns to the same explicit binary collation, explicitly collates both comparison operands and the NULL original-unit projection in migration 029. The runner logs each migration and verifies the actual `sys.columns` collation metadata before importing. No input bytes, CSVs, IDs, values, old 001/026/027 migrations or certified scopes modified. Real SQL rerun passed; see final review below.

## Final additive S09 review — 2026-11-26

**S09 PASS for the defined recovered structured-cell scope.** Owner real SQL Server 2022 Developer 16.0.4325.4 executed 001/026/027/028/029 at `9a839e0a87e1ea36d610b03b65a669db33bc6cc3`; 3,875 base + 10,147 recovery rows, zero new rows on second loads, full-field equality twice, 14,022 lineage matches, 202 snapshots, 6,566 combined semantic groups (36 conflicts), 2,348 recovery same-report pairs, unified full-field view and mutation rollback all passed. The earlier collation error is resolved on the real engine. Independent review matched all five DDL SHA-256 values using Windows CRLF, all three recovery export compressed/raw hashes and live Git blob IDs, archive provenance and source preflight; the SQL run itself was owner-executed. [SQL evidence](recovery_20261125/sql_integration_evidence.json) · [independent review](recovery_20261125/s09_review.json).

Final source-specific 26-column exports: [5,495 wholesale](../refined-wholesale/processed/wholesale_recovery_observations.csv.gz), [4,652 margin](../retail-margins/processed/margin_recovery_observations.csv.gz), derived without changing IDs or values by [route_recovery_exports.py](route_recovery_exports.py), with repeat byte-identical output and all-field verification. The three original extraction files remain frozen evidence/runner inputs; **do not load them in addition to the routed files**. The base exports remain untouched. [Wholesale S09](../refined-wholesale/CERTIFICATION.md) · [Margin S09](../retail-margins/CERTIFICATION.md). No persistent DB, new Actions or new dataset ID. Remaining 16 failed acquisition candidates and 182 exclusions remain documented; no claim of exhaustive history.
