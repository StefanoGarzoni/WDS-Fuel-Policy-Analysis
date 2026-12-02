# IEA Global EV Trends — cumulative P05 candidate (2026-12-02)

**P01–P04 complete for selected acquisition frontier; P05 native supplementary candidate verified; P06 real SQL and P07 publication pending.** Existing 043/045 certification unchanged. [First batch](FIRST_BATCH_REVIEW_20261202.md).

## Source and acquisition evidence

Residual owner ZIP `WDS_IEA_TRENDS_RESIDUAL_20261202-191710.zip`, 53,915,016 bytes, SHA-256 `07afca95aa04073cf20644e26b9e6a17b241f140acad65c5186218bc45413eaf`. ZIP CRC, unique entries and 142/142 member size/hash checks PASS; 128 retrieved, 13 existing Git transfer copies, one Category 2 reference. All 11 deferred chapters and 75 deferred charts covered, plus 41 discovered chart links; zero errors and zero deferred extra links. 2023 variants: 34-page launch presentation and 142-page full report, not two editions. Existing transfer copies are retained inside the exact handoff archive for audit, not counted as new source vintages. Policy Explorer 2025 is Category 2 reference only; colleague scope unchanged. No general public redistribution rights inferred; retain private original archive.

## Cumulative native candidate

| Representation | Positions |
| --- | ---: |
| 2025 workbook v1.2 | 16,436 |
| 2017–2019 annexes | 9,835 |
| 2013 selected printed historical values | 48 |
| 2025/26 model assumptions | 54 |
| July 2026 selected periodic claims | 12 |
| Chart matrices incl. 25 explicit ragged positions | 8,492 |
| Chart options points | 174 |
| Total | 35,051 |

176 distinct contributing source snapshots/documents. 29,726 numeric, 5,263 blanks, 30 explicit missing, 25 ragged absent, seven text/range tokens (one malformed token and six ranges); 1,262 numeric zeros and 198 signed negative tokens, including plotting geometry. Never interpret all signed chart values as observed changes. 168 distinct primary charts: 163 CSV matrices, 8,467 original physical CSV value positions, 174 options points, 160 trend-native chart documents (7,968 positions), eight cross-category references (698 positions). Native axes, units, labels, full CSV/option attributes and source IDs retained; alternative representations must not be summed.

2013 printed map covers 15 countries and two quantities each (including South Africa N/A), plus 14 BEV/PHEV sales labels, two approximate global sales and two EVI charger totals. Original report definition includes FCEVs; non-residential EVSE not equivalent to later public-access definitions. 2026 annex A pp. 268–269: 44 fuel economy/mileage model inputs, no invented year or national geography. 2025 annex A p. 163: 10 heavy-truck fuel economy model inputs for 2024/2030. July 2026 report pp. 5,9,10: H1 country rounded sales differences IT +75,000, DE +140,000, FR +95,000, ES +40,000, UK +100,000; seven global/European change/share statements including separately labelled full-year expectation. H1 waterfall chart's negative endpoint is plotting geometry, not negative sales.

13 original PDF documents (1,692 pages) screened for relevant terms; 617 candidate pages. Selected printed values/annexes extracted; remaining body text and figures not claimed as exhaustively transcribed. No estimates from unlabelled chart pixels. Native charts not a harmonized panel; no complete monthly country feed claimed. Preserve estimated, historical, subannual and projection labels, no imputation.

### Cross-vintage exact native keys

14,616 distinct 2025 historical keys; 25,517 2026 historical keys. 10,904 common exact native keys, 8,752 identical, 2,152 different, 3,712 only 2025 and 14,613 only 2026. Focus comparisons 1,338, differences 276. Different labels (including Battery demand vs Battery deployment and oil displacement variants) deliberately not semantically coerced. Changes may reflect precision, revision or scope; not data repairs.

## Verified replay and proposed SQL

Baseline `870721b2dc68f72d6f8380d6a82098b20004be41`. Two full independent local execution directories; all five export SHA-256 pins identical. Reverse coordinate audit 16,436 workbook + 8,666 chart positions (incl. explicit ragged) verified directly from XML/HTML. 9,835 legacy cells checked against preserved coordinate context plus pinned geometry/independent row-text extraction; 114 selected other PDF facts checked by pinned extraction patterns and page coordinates. No second visual transcription of every PDF value. Local type/width/decimal/key preflight and corrupt archive negative gate PASS.

| File | SHA-256 |
| --- | --- |
| supplement_cells.csv | 0d0287c65e9bec51d9b5e3c3d0a7f6986e484a3d5a5e308f606abdf5929f253e |
| supplement_documents.csv | 1e4d257c78198202645f1029d84c8d059f2e79afb1e56512cadc817b957ee956 |
| supplement_qa.json | 449f0202fc8c97cb0e29c17553dcebf7a70bc47a8ae2c19d6bfb59bf33381213 |
| supplement_snapshots.csv | 0d7b77a9c7dfb34580fe43eaed632946b4442477d9a4e127b661cfd011140afd |
| vintage_differences.json | c80946b34fe139082f945ac1e0ae75e90fea2dd807d5170b82531f2311fbfc52 |

Candidate manifest SHA-256 `c70b58482d113ed6d4b24717259d2bcc15d35a97b02b479f752fccbc3bbeb1d0`. Runner `b69935c3f95bdf6c4def8664578c7898a7ce2196a33a29a5f3f71943fe048b82`; normalizer `7b89ae7cf3b9e2ebbcd6731d673da1cc2d54d376787e1ceca1d8c8e8d63cf2bb`; proposed DDL 065 `1da86ae69cf22b87c90facb361b257856e9fc5224053dff18579e6b7ad86471c`; reviewer audit `ea0b92b4857c39958b5a956ae11ed13cf2adcb098c0f2b9e348e390e12f58831`. Handoff ZIP `WDS_IEA_TRENDS_SQL_HANDOFF.zip` SHA-256 `9c2d14c8e1d14dd954ddd222345cfba8572614be4bdc54f410c39d785d9e7aae`; contains tested replay code, proposed SQL and hash-pinned evidence. Actual 065, runner and archive publication staged by owner only after real SQL PASS.

P06: disposable SQL Server 2022, joint baseline 043/045 load 41 snapshots, 108,874 annual positions, 33 affordability chart documents, 1,551 chart positions. New additive 176 snapshots/documents and 35,051 cells, 217 combined snapshots. All seven original views exact before/after, two-pass all-field equality, zero repeat inserts, independent SQL cross-vintage counts, five negative rollbacks, trusted FKs, post-rollback readback. Proposed separate native table avoids changing legacy constraints or affordability chart views. New views: 16,424 deduplicated workbook vintage rows, 5,282 numeric legacy printed/annex, 54 model assumptions, 12 periodic statements, 7,968 trend-native chart positions. No permanent DB, no integrated B01–B06 claim. Owner gate required; SQL Server and PowerShell not available locally.

P07 planned private release `iea-trends-supplement-20261202` with both exact owner archives and normalized candidate, fresh retrieval/hash checks, candidate branch only pending independent certification. No schema change on main yet.

## P06 attempt 1 — SQL transport failure and R2 correction (2026-12-02)

Owner replay reproduced all candidate pins; baseline snapshots loaded 41/0. Annual baseline JSON insertion failed SQL Server 8114 (nvarchar to decimal) before new data or release publication. Original runner used json.dumps(default=str); independent raw 2026 workbook inspection found three scientific-notation values in H9411, H10168 and H10638, e.g. 9.9999999999999995E-7. Fixed-point decimal text 0.00000099999999999999995 preserves the exact value. Specific failing batch/row was not logged in R1; this is the identified transport defect, not a source correction.

R2 uses exact Decimal fixed-point JSON serialization and preflights every numeric row for decimal(38,23) representability. Six actual SQL OPENJSON probe cases precede the full gate; failures print batch keys. Local 49,375 workbook values (three scientific tokens), 29,726 numeric supplement values, all 35,051 supplement JSON positions, exact full replay, boundary and invalid cases PASS. No float conversion, no rounding, no changed normalized export or DDL. SQL and PowerShell not locally executed. Runner SHA-256 `8cb3863c0cca983867d1f3a87021e1b0671b5e67cfa51bf1ea68d2f57c2b0646`; corrected handoff `WDS_IEA_TRENDS_SQL_HANDOFF_R2.zip` SHA-256 `f3944ad33d3f59df10d9c93225627ea0ea61c2ec07ecc25141b05f5d1150cbee`. Supersedes R1 runner and ZIP pins above only. P06 remains open; rerun isolated full gate with both same original archives, then candidate publication if PASS.

## P06 attempt 2 — native period domain failure and R3 (2026-12-02)

Owner R2 real SQL: all 6 decimal conversion probes PASS; preflight 105,790 baseline annual numeric values (6 scientific tokens), 1,346 baseline chart numeric values, 29,726 supplementary numeric values. Exact two-pass load PASS for 41 baseline snapshots, 108,874 annual positions, 33 chart documents, 1,551 chart positions, 176 additive snapshots and 176 additive documents. New cells failed 547 at batch start 3000, constraint CK_iea_trend_supp_cell_period; publication not reached.

Exhaustive native census identifies 1,474 workbook rows incorrectly rejected by the 2030-only Projection-STEPS predicate: 2020=281, 2021=296, 2022=293, 2023=289, 2024=315; 2030=346; total=1,820. Corrected domain is exactly (2020,2021,2022,2023,2024,2030). Historical 2010–2024 remains separate. These are native category/year combinations, not asserted observed history or forecast availability. No source token, normalized export, manifest or baseline schema changed. Earlier shorthand describing all 1,820 projection rows as 2030 was incorrect.

Local full predicate replay (SQLite with equivalent JSON validity and non-null token tests; not SQL Server) reproduces 1,474 old period violations and zero corrected violations across all 7 CHECK predicates, 176 documents and 35,051 cells. Native FK/key census, declared widths, exact Decimal wire, 5/5 frozen export pins and four local negative predicate tests PASS. R3 additionally stages the full new documents and cells in temporary SQL Server tables with canonical types; exact readback and all actual CHECK definitions evaluated before baseline bulk load. Old view definitions and full baseline view contents checked, trusted CHECK/FK and six negative rollbacks including invalid STEPS year 2029. Real SQL and PowerShell not locally executed. Runner SHA-256 `5dd0e149a68cf58829272d5a79d71c314f4eb10ef3877ad577f4505e19e5b74e`; corrected proposed 065 SHA-256 `65415f545b02648be2a9d43e1c292a0396bfe34689e788c59332f8adba45b995`; R3 ZIP SHA-256 `fab9e9498377e64a63fe688ab4b14c0dec3f08273d5573b1f606324ff6084cc1`. Supersedes R2 handoff pins and proposed 065 only. P06 remains open. Rerun full isolated gate; no new source download.

## Final R3 result

P06/P07 PASS for selected scope; [certificate](CERTIFICATION_POST_S09.md). All seven baseline views, 136,862 numeric wire values, seven CHECK predicates, six negative rollbacks and zero second inserts passed real SQL; all three asset digests/fresh retrieval verified. Prior candidate pins superseded only as specified by R2/R3. No permanent deployment.
