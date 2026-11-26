# Recovery extraction completion — 2026-11-26

Status: reproducible structured printed-cell extraction of the recovered corpus complete for the defined scope. Additive S09 subsequently passed; see final review below. Base certificates unchanged.

## Evidence and counts

- 145 original PDF byte objects already retained in pinned Git archive commit `9cdd2804edeac8c4aa2e7a49238c847a6254ae41`; 16 acquisition failures remain.
- In addition to 3,016 prior FIGISC national cells (2,262 quotes + 754 margins), [extract_recovered_reports.py](extract_recovered_reports.py) yields **7,131** new source cells (3,233 quotes + 3,898 margins).
- Total **10,147 candidate rows**: 5,495 quotations and 4,652 margins, from 127 PDFs, 153 distinct source-ID/PDF snapshots. No duplicate IDs or physical source-cell keys across the two recovery extractors. 123 of the 141 other acquired PDFs yield target rows; 18 early OPEC reports have no verified target table. Zero layout errors. The remaining four acquired FIGISC national documents were handled in the earlier extraction.
- PyMuPDF 1.26.7. Two full executions of the new extractor produce byte-identical per-dataset gzip CSVs, combined CSV gzip and full QA. See [completion evidence](recovery_20261125/extraction_completion.json) and [full QA JSON gzip](recovery_20261125/recovered_qa.json.gz). [Wholesale candidate CSV](recovery_20261125/recovered_wholesale.csv.gz) · [margin candidate CSV](recovery_20261125/recovered_margin.csv.gz) · [earlier FIGISC national candidate CSV](recovery_20261125/figisc_historical_observations.csv.gz).

| Original source / actual target table | Literal cells | Coverage / interpretation |
| --- | ---: | --- |
| MIMIT 22 archived monthly report vintages | 3,188 | 1,594 quotes + 1,594 margins; both fuels Jan 2022–Dec 2025, 44 charts. Old 1008×756 layout starts Jan 2022; Dec 2025 compact report starts Jan 2024. Printed axis endpoints checked visually (42 old charts), native date labels checked where available, consecutive exact bar counts checked. Geometry only rejects mismatched printed tokens; no values derived from heights. All 3,188 target printed slots accepted. |
| FIGISC network annual gross/net tables | 512 | Four product/service blocks per report; gross and net-of-biofuel for branded and no-logo averages, annual 2015–2025 (2024 Q1 and 2025 H1 partial periods remain partial). No net profit claim. |
| FIGISC network annual brand tables | 1,024 | Brand and network means, exact annual/partial periods; preserve literal 2- or 3-decimal precision. |
| FIGISC network monthly tables | 768 | Jan–Mar 2024, Jan–Jun and Jan–Dec 2025, plus printed year/partial-year means. Repeated period evidence is not another independent time period. |
| IEA Mediterranean FOB monthly spot tables | 979 | Oct 2000–Nov 2011 overall; preserve exact grade and separate gasoil/ULSD vs petrol, not CIF; use first 3 monthly columns only, exclude weekly observations and differentials to Urals. |
| IEA Table 8 summary (four 2001 pages) | 112 | 1997–2000 annual, quarters and Jul 2000–Mar 2001 monthly columns, source-printed periods, separate summary series. |
| OPEC Mediterranean refined product monthly tables | 548 | May 2004–Nov 2011 overall; grades 0.15 g/l, unleaded 95, 0.5% sulfur gasoil, 50 ppm, preserve actual delivery-basis wording (cargoes or unspecified), not assumed CIF. |

## Discrepancies and limits

36 conflicting same-semantic-key groups in this new extraction: 14 OPEC, 7 IEA, 11 MIMIT (4 quote, 7 margin), 4 FIGISC network (3 annual brand, 1 monthly). All source vintages and printed values retained. No first-wins, average or revision override. Exact grouping dimensions include service, network, grade/measure basis, delivery basis, frequency and unit. Earlier national FIGISC extraction remains distinct.

182 QA gap records include 128 original brand not-applicable `///` cells, 36 nonnumeric/ambiguous international printed slots (35 IEA, one OPEC source NA) and 18 OPEC reports lacking the verified target table (2003 and early 2004). Values from other region rows, graph lines, weekly/differential columns, annual percentage changes, unrelated measures and prose are not silently treated as target observations. Missing publication vintages remain documented. IEA spot row labels use full native text, with an explicit rejection of NY Harbour rows, and header-period correspondence checked against issue date; IEA summary actual year/quarter/month headers govern. No claim of complete original daily/weekly quotation feed, no continuous pre-1996 Italian series, no claim that all public sources have been exhausted.

Next gate: additive SQL schema retaining original unit and semantic dimensions, full original-source preflight, comparison to existing base, owner-run real SQL Server 2022 test. No Actions. Final placement of certified exports in the existing dataset directories awaits real SQL evidence.

## Additive SQL integration — prepared 2026-11-26

The offline source preflight passed for **10,147 recovered original cells**, 153 source-ID/PDF snapshots, 4,582 semantic groups, 36 conflicting groups and 2,348 exact same-report quote/margin pairs. All 189 archive checksums and the three candidate-export hashes passed; no PDF SHA overlaps the frozen base archive. See [offline evidence](recovery_20261125/recovery_sql_preflight.json). This is not real SQL execution.

[DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) adds `wds.reported_fuel_market_recovery_observations` without editing the certified 026 table; [DDL 029](../../database/schema/029_reported_fuel_market_recovery_views.sql) defines the unified original observation, exact semantic-group and same-report component views. Preserve original units, archive and PDF hashes, page/locator, network, basis, delivery and publication vintage. An agreed value exists only when all comparable originals agree; conflicts remain visible. Original base unit is NULL in the unified projection where it was not independently recorded. No persistent database is deployed.

[Local runner](run_gap_sql_local.py) revalidates both original ZIPs and all processed exports, creates an isolated SQL Server 2022 Developer container, checks all 14,022 rows (3,875 frozen + 10,147 recovery), 202 snapshots, exact group/join views, twice-imported full fields, zero second-load inserts and mutation rollback; writes `WDS_CIF_GAP_SQL_EVIDENCE.json` in the owner's home. Actual execution and independent review completed. No GitHub Actions.

## Final additive S09 review — 2026-11-26

**S09 PASS for the defined recovered structured-cell scope.** Owner real SQL Server 2022 Developer 16.0.4325.4 executed 001/026/027/028/029 at `9a839e0a87e1ea36d610b03b65a669db33bc6cc3`; 3,875 base + 10,147 recovery rows, zero new rows on second loads, full-field equality twice, 14,022 lineage matches, 202 snapshots, 6,566 combined semantic groups (36 conflicts), 2,348 recovery same-report pairs, unified full-field view and mutation rollback all passed. The earlier collation error is resolved on the real engine. Independent review matched all five DDL SHA-256 values using Windows CRLF, all three recovery export compressed/raw hashes and live Git blob IDs, archive provenance and source preflight; the SQL run itself was owner-executed. [SQL evidence](recovery_20261125/sql_integration_evidence.json) · [independent review](recovery_20261125/s09_review.json).

Final source-specific 26-column exports: [5,495 wholesale](../refined-wholesale/processed/wholesale_recovery_observations.csv.gz), [4,652 margin](../retail-margins/processed/margin_recovery_observations.csv.gz), derived without changing IDs or values by [route_recovery_exports.py](route_recovery_exports.py), with repeat byte-identical output and all-field verification. The three original extraction files remain frozen evidence/runner inputs; **do not load them in addition to the routed files**. The base exports remain untouched. [Wholesale S09](../refined-wholesale/CERTIFICATION.md) · [Margin S09](../retail-margins/CERTIFICATION.md). No persistent DB, new Actions or new dataset ID. Remaining 16 failed acquisition candidates and 182 exclusions remain documented; no claim of exhaustive history.
