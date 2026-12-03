# Final three datasets — cumulative post-S09 P05 candidate (2026-12-02)

**Selected acquisition and normalization verified; P06 SQL and P07 certification pending.** Frozen main `7a5d4552c67e5bf2ea41e04b7364cb743d952e56`. [Acquisition plan](FINAL_THREE_REVIEW_20261202.md). No canonical DDL change yet.

## Acquisition

Owner archive `WDS_C3_FINAL_ACQUISITION_20261202-220303.zip`, 20,559,998 bytes, SHA-256 `764c4235446d0f4b37d2848957a0e475df4a1f60d9629dd5a764aa7c8c5253a0`. 62 members; all 52 acquired object hashes verified. Exact binary Git extraction of 659 files (188,411,901 bytes) PASS. Prior checkout/archive byte discrepancies bypassed by direct cat-file. Ember 6 retrieved; EAFO 19 retrieved, 11 HTTP 404, 38 cap-deferred; UNRAE 27 retrieved including 12 PDFs. All workers completed, no 403/429. Acquisition PASS does not certify unavailable data.

## Candidate

| Source | Prior physical rows | Additions | Combined |
| --- | ---: | ---: | ---: |
| Ember | 47,075 | 46,550 | 93,625 |
| EAFO | 17,560 | 177 | 17,737 |
| UNRAE | 64,424 | 1,296 | 65,720 |
| Total | 129,059 | 48,023 | 177,082 |

- Ember: 46,489 new sales rows + 61 fleet rows; 3 new source snapshots including methodology. Native keys: 44,742 unchanged, 1,617 changed, 130 added, 655 removed. All removals Brazil, methodology changes to passenger cars only; 920 changed Brazil and 640 World. 17 fleet estimates changed. Italy November added, previous Italy rows unchanged. Other focus latest October. 440,473 arithmetic checks conform; 61 fleet/latest-date links. Both vintages retained.
- EAFO: November 2025 HDV workbook, 3 sheets, 25 countries plus published total (26 rows per sheet), 156 positions; 6 subtotals reconcile over reported values, blanks not zeros. Locations, stations, station types distinct. France AC power-class vintage 21 positions; 11 identical CSVs refer to 217 already-certified positions, not copied. 149 numeric/28 blank; 4 document occurrences, 2 new snapshots; combined 487/451. 11 renewed 404s, 38 deferred routes and 87 historical map references remain explicit. No claim of exhaustive source recovery.
- UNRAE: 12 new PDF snapshots, 11 verified publication dates Dec 1, group PDF date unverified. 896 structured market cells (340 powertrain, 150 user, 280 segment, 120 geography, 6 CO2 weighted mean), 396 CO2/channel and 4 press totals. 711 arithmetic checks, 707 conform, 4 printed share discrepancies flagged. Existing 035 reused; nonpowertrain totals have separate metric labels. 10,879 native numeric-looking/dash tokens in nine ancillary PDF reports, separate proposed 067 table, not analytical observations. 72 residual credit pages screened; lower-value raster/prose deferred rather than falsely certified. Nine historical months, 21 hints, 25 previously unknown dates remain. No imputed values.
- November Ember vs UNRAE method counts agree: BEV 9760, PHEV 16708, ECV 26468, all 132474. YTD differences (Ember minus UNRAE): -26, +3065, +3039, -1359. UNRAE press totals use different scope; do not merge. Prior 40 monthly matches and new 4 form 44 retrospective comparisons.

## Verification and handoff

Two byte-identical normalizations; independent reverse source field/coordinate audit, key/FK census and declared SQL type capacity PASS. 18 locally equivalent CHECK predicates, 224,237 evaluations, zero violations. SQL runner self-test PASS. Frozen export manifest SHA-256 `404451861135f2ac677d2a2fcffe38664e17813581397a46e4e50151dc27a722`; reviewer audit `fbef90329f6c069ef9cf2506f71925de6c24d0055007147cd3cca35a3a5b95ed`; type audit `fad848674cf42582f26d0e1bffa98b245d5d29897d3ed84e89f959da14f09c11`; predicate audit `06303c6d7db1fdb15d40f359c89a578a4691016eb1e4ad4746bae8886e14c7de`.

Handoff `WDS_C3_FINAL_SQL_HANDOFF.zip` SHA-256 `ef43c7e62f0d77a290a954a25f9c0236842cdc03d8381d8ded938091ba950f19` (31,032 bytes). Normalizer `b1278826fbe7b1fae1a8243b2bb5513fe7dd60b859423ee1b8f3d1fb3ef7062b`; verifier `c30abaa387997092acd1cb65ae703ae8e5fa9e0e5359d52ff6791f2e92bd419e`; SQL runner `54f63923e84d39079fc743d22c53a5e125aa0093078f9f63d76f6cdac24b068a`; proposed 067 DDL `f793df679fdacd687488063cb25f432e8a90e008b79899bf11fb32341d7ff38c`.

One disposable SQL gate: pinned original normalized baseline via binary Git blobs (not complete raw-to-baseline replay), actual SQL metadata types and constraints before loading, exact twice and zero repeat inserts, trusted FK/CHECK, six negative rollback cases, old-vintage view regression, November/January–November matches, retrospective MASE join and fleet latest-date link. Expected 698 source snapshots across the three datasets, 177,082 structured observations, 10,879 separate native tokens. Prior views preserved for old vintages; expected UNRAE view 464→468, EAFO 952 unchanged. Python 3.11, PyMuPDF 1.26.7, openpyxl 3.1.5, pyodbc 5.5.0, Docker Linux/SQL Server 2022 and authenticated gh. Real SQL and publication not executed locally. Private release and candidate branch only on gate success; P07 after review. Integrated B01–B06 remains separate.

## P06 attempt 1 — Python DDL decoding correction (2026-12-03)

Owner execution: dependency fallback succeeded; loader self-test, frozen normalization, coordinate audit, local type audit and all 40 baseline export/source pins PASS (681 previous snapshots). SQL Server 2022 startup and disposable database creation reached. DDL application aborted before bulk load with Python LookupError: unknown encoding utf8-sig. No release publication reached. Runner finally block invokes disposable container removal; actual removal not independently observed.

R2 changes the runner and handoff manifest only; DDL, original archive, candidate and all normalized export pins unchanged. Canonical codec utf-8-sig replaces invalid utf8-sig. DDL batch decoder preflight over all 11 migrations before Docker startup; per-migration diagnostics; actual apply function tested locally against recording cursor with UTF-8/UTF-8 BOM, LF/CRLF and actual 067 migration bytes. All literal codecs and Python compilation PASS, full raw normalization replay and coordinate audit byte-identical to frozen manifest/audit, local typed candidate audit byte-identical. No local SQL Server execution. R2 runner SHA-256 `62aff713da2182094c59d912cdae91189306f4c9d314ca78a0b233d2f4d192ad`; R2 handoff `WDS_C3_FINAL_SQL_HANDOFF_R2.zip`, 31,453 bytes, SHA-256 `1a8197d35e72f9b4f56bd28e13becd4512e0047e80ebc038ac9b69985cf4beff`. Supersedes only R1 runner and ZIP pins. Reuse existing Windows venv, fresh output and same acquisition archive. P06/P07 remain open.

## Final R2 outcome (2026-12-03)

Real SQL and P07 PASS: [joint certificate](CERTIFICATION_FINAL_THREE.md). All 27 actual CHECKs zero violations, 17 load groups exact twice, six rollbacks, two assets verified. French AC 21 exact values, distinct bytes only. No permanent DB.
