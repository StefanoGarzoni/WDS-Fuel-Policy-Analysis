# IEA Global EV Trends — S09 certification

**S09 · Analysis Ready (2026-11-29), defined 2026 trend and 2016/2020 statistical annex scope.** [Dataset](README.md) · [Discrepancies](DISCREPANCIES.md).

| Scope | Verified count |
| --- | ---: |
| Modern CSV / XLSX trend positions | 26,793 / 26,793 |
| Legacy PDF tables / positions | 23 / 6,699 |
| Total physical positions / numeric / blank | 60,285 / 57,201 / 3,084 |
| Legacy numeric positions / pre-2010 subset | 3,615 / 335 |
| Modern distinct keys | 26,778 |
| Historical valid / projection views | 25,512 / 1,261 |
| SQL rows including snapshots | 60,291 |

Annual historical 2010–2025 in the 2026 edition, legacy annexes 2005–2019, scenarios STEPS (640) and CPS (621) at 2035. No conflation of history, estimated indicators and future scenarios.

## Immutable inputs and reproducibility

All four original files and five export hashes are pinned in the [candidate manifest](processed/sql_candidate_manifest.json).

| Local original | SHA-256 |
| --- | --- |
| `EV data by country 2026.xlsx` | `cb6c056fd2c495ee0d52369e547119b5519f3a8df98cab6579a1d4c88bd3561a` |
| `GEVO2026 Policy Explorer.pdf` | `9c84eba7c434ca3138a7a0289d75b4014bd23825d9f55a08a0aa738a7f8fb510` |
| `WDS_IEA_EV_20261129_185436_013878.zip` | `48a31069766b6e5290064f4b7d1c85640bc8381924cf4521d0afca528ae8f9e7` |
| `WDS_IEA_EV_RECOVERY_20261129_190909_075341.zip` | `2c4b1378a7427cc6dc9f60393f1dc1db288594f5d9742bca26806e4d24ab787c` |

[DDL 043](../../database/schema/043_iea_ev_observations.sql) · [Normalizer](normalize_iea.py) · [Legacy parser](extract_legacy.py) · [QA](qa_iea.py) · [SQL runner](run_iea_sql_local.py). Tested candidate [ca04a0a](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/ca04a0a8ec593b3ec04197359d188fe5769b6d34); complete originals and exports retained locally, not redistributed.

## Gates

| Stage | Evidence |
| --- | --- |
| S01–S03 | Official workbook v2, historical CSV, both 2035 CSVs and two historical reports; targeted empty API probes documented |
| S04–S05 | 49,360 common keys, 0 differences beyond Float32; 15 duplicate keys and five invalid shares preserved; 710 legacy arithmetic checks within printed precision; 579 legacy overlaps, 310 unequal printed values |
| S06 | Independent full replay from four originals; all five export hashes and 12 frozen candidate Git blobs match; no source corrections |
| S07 | SQL Server 2022 Developer 16.0.4325.4; 6 + 60,285 rows, exact all-field equality on both imports, zero second inserts |
| S08 | Four exact view counts; five invalid shares, 335 pre-2010 numeric positions, two retrospective Italian comparisons; negative mutation rejected and rolled back |
| S09 | [SQL evidence](processed/sql_integration_evidence.json), [independent review](processed/s09_review.json), [QA summary](processed/qa_summary.json); parent documents, ER and registry synchronized |

## Limits

- Original values and printed units retained; historical model-based estimates are not direct measurements. Modern workbook values are rounded to two significant figures. Do not sum CSV and XLSX, overlapping geographical aggregates or different editions. Legacy blank cells are not zeros.
- Five UAE van shares exceed 100% and are excluded from valid historical view, not corrected. Legacy vintage discrepancies remain explicit.
- Price rows (26,007 CSV / 22,582 XLSX) reserved for vehicle affordability. Policy Explorer retained for Category 2. Other annual editions, separate monthly 2026 products and report body/figure data beyond the 23 annex tables are outside this certificate.
- Owner executed real SQL; review independently replays original extraction and preflight, not a second SQL server run. Comparison uses frozen certified reference values, not full simultaneous source integration. No first-publication timestamps, permanent deployment or blanket redistribution rights claimed.

**Additive supplementary scope:** [post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md), 35,051 positions and 065 certified. Original baseline unchanged.
