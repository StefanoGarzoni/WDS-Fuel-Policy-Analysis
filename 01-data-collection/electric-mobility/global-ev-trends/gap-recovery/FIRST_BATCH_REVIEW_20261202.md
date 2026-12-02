# IEA Trends — first batch evidence and final acquisition frontier (2026-12-02)

**P01 full owner CSV census PASS; P04 first batch verified; P05 partial native profile; final acquisition and SQL pending.** [Original plan](POST_S09_REVIEW_20261202.md). No schema change.

First ZIP `WDS_IEA_TRENDS_POST_S09_20261202-190016.zip`, 36,218,496 bytes, SHA-256 `fd732a4712c0bd2851828a0c0caaaccdef21a0ff0152e277fe64f218d7f1b151`. Reviewer ZIP CRC, unique names, 93 object hashes/sizes PASS. 106 request records: 92 retrieved non-empty, one empty 2026 API payload, 11 shared originals, one unchanged annual payload, one ambiguous PDF pair, zero HTTP errors. Manifest SHA-256 `81bb8d2629e3b2a93f789707f8ec9ce1c49c7af1d66453130e566f667b628356`; baseline audit SHA-256 `882f2b5a08a82d5161c8002dfe84cceaebf57dd5f296fbced5337ad9981107dd`.

Baseline owner CSV pin matched; 60,285 positions, 57,201 numeric, 3,084 blanks, 162 genuine zeros, no physical duplicates, 190 historical focus series; absence within 2010–2025 axis is census, not proof expected coverage. Annual API unchanged, 2026 empty; no invented annual data.

## Reproducible first profile

[profile_first.py](profile_first.py) exact locally executed Git blob `f7a7f28bd02356293c8879952dd1797839c5e8f0` SHA-256 `f7eae61f9a15663c6321e9ea4c7e89498eb3f19b000df8f5b609c36e8bd63001`; Python/PyMuPDF 1.26.7. Two complete runs produced byte-identical four exports:

| Export | SHA-256 |
| --- | --- |
| workbook_2025_rows.json | 058cee87ffb09e5ee843a1b55cedaf7601481d66bb253790aa995b13f4cb8f73 |
| legacy_annex_cells.json | 4d30ae2e2d9c4cbcb74f03009488fdd3910ac0a93ace3aff06de1ccaa437089a |
| charts_native.json | 45b79cdd19199f225b73d827914e188fa4a30942bd5443ef3db96777445aaebb |
| profile.json | 597534f858343ae8af49c8c508d0b8d059712a08fc7c9a757e50f4b1e701fbc7 |

Workbook exact attached bytes match archive, SHA-256 `309c6342bb730d1b565553b6f57f6ef7a5f436d164af81dbcc6a2dc8ab35699d`, 936,334 bytes, version 1.2 published 25 July 2025 per Notes. 16,436 numeric physical rows; 14,616 Historical (2010–2024), 1,820 Projection-STEPS (2030), 16,424 distinct keys, 12 identical India truck projection duplicates, zero conflicting duplicate, zero negative/zero/invalid share. 63 regions, 9 parameters; focus historic IT 300 DE 379 FR 440 ES 325. All cached aggregate groups verified against formula lookup. Preserve vintage and source units; do not sum overlapping geographies.

| Legacy edition | Tables | Positions | Numeric | Pre-2010 numeric | Zeros |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2017 | 9 | 1,512 | 950 | 167 | 14 |
| 2018 | 12 | 3,549 | 1,833 | 198 | 5 |
| 2019 | 15 | 4,774 | 2,453 | 234 | 28 |
| Total | 36 | 9,835 | 5,236 | 599 | 47 |

4,599 blank cells; geometry-based allocation and independent full row text sequence agreement, source page/table/year/row/column/bbox retained. 2019 A.5 printed `191.` retained as token; parsed numeric 191, no precision correction. Italy/Spain not disaggregated, included in Others; 2017–2019 edition comparisons are not new independent observations. 2013 report body and other report body tables remain to review; no full content transcription claim.

52 primary chart pages, 51 matrices with 3,115 native value positions and 33 option data points (including alternative representations); one options-only chart. Raw attributes and parsed config retained, not yet harmonized observations. Preserve signed oil displacement, mixed axis units, ragged rows, repeated categorical labels and projected estimates. Some chart content belongs in policy/affordability; disposition after semantic review.

Policy Explorer 2025 owner PDF 34 pages, 693,990 bytes, SHA-256 `0ddae81b603b6b4741183106d11b8d39353fc8eb02e57b8adca90f7f60021521`. Archive reference only for Category 2; no extraction into trend facts or change to colleague's scope.

## Final acquisition

[collect_residual.py](collect_residual.py): both public 2023 PDF variants, all 11 frozen deferred chapters and 75 deferred charts; up to 100 additional chart links from those chapters, all remaining links recorded. Exact shared Git originals copied into transfer namespace for reviewer access, not treated as new sources or duplicate archival assets. Frozen 2026 workbook transfer allows cross-vintage comparison. Optional exact owner Policy Explorer PDF retained as category 2 reference. Source download still fails reviewer DNS; actual owner execution and self-test pending. After this batch, review all material residuals, combine normalization, one cumulative real SQL gate and private publication. No SQL or P07 claim.
