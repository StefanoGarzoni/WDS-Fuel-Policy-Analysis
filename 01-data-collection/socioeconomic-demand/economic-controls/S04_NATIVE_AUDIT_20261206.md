# ISTAT economic controls — S04 native structural audit (2026-12-06)

**Status:** selected SDMX native structural audit complete. Historical BIFF8 workbook cell profiling, cross-flow semantic reconciliation, normalization, DDL and SQL still pending. No new S09. Previous traffic/tourism R3 commit e295cf1294afaa3f5a46e56a446b035816608eb4 verified after interrupted conversation; no lost repository work.

## Verified baseline and recovery

17 baseline flows, 45,289 native series, 4,050,753 positions: 3,996,071 numeric, 54,682 missing, zero unexpected nonnumeric tokens. Actual 42 original SHA/size, ZIP CRC, receipt/manifest equality verified independently. Every native series key and period unique within its original flow, valid FREQ A/M/Q and date, exact referenced DSD dimension code membership (zero unknown codes); all 17 owner observation/series/missing/period/observation-attribute-name count profiles matched. No assertion that all attributes' semantics or all inter-flow facts are equivalent.

Employment-rate recovery: previous [R4 audit](S03_ACQUISITION_R4_20261205.md) already verified 338,420 original positions, 49,320 equal repeats, 289,100 distinct numeric native keys, 1,180 series, 59 editions and no conflicting overlaps. Additional actual check against exact DSD SHA 9b3c41c7fcb6753456476a242eaa9a47570c7c8805a89f91eede83d54f0516d6 confirmed every series dimension code across the five delta responses; FREQ 1, REF_AREA 1, DATA_TYPE 1, ADJUSTMENT 2, SEX 3, AGE 8, EDITION 59 distinct codes. This additional membership check was run directly using the audit codebook helper; the R4 recovery audit is separately reproducible.

Combined after only employment-window dedup: 4,339,853 positions = 4,285,171 numeric + 54,682 missing. Raw physical SDMX positions 4,389,173, no final unique macro fact count claimed. Distinct flow-scoped series 46,469, not a count of independent economic phenomena. Four industrial bases 2005/2010/2015/2021 use same DSD with separate DATA_TYPE codes; preserve those bases. Monthly labour series contain 59 editions; preserve the edition and age/sex/adjustment. GDP and resources/uses quarterly have potentially overlapping indicators and differing edition coverage; exact semantic overlap evaluation pending.

## Replay

[audit_istat_s04.py](audit_istat_s04.py) (Python 3.11+ and lxml), SHA256 `91c14d159d9139aa038662ffc39fe7211656a66b689fc9edbed3b2374457f115`, Git blob `bb7aa5c41541d787778666edd570aae65c1813e6`. Full single invocation hit reviewer container time limit; completed actual runs in three disjoint groups, all 17 baseline flows covered exactly once in final reports. No bypass or weakening of checks. Each group independently verifies archive integrity. Use the already-published pinned baseline archive and run from this directory:

```sh
python audit_istat_s04.py --base WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip --families industrial_2015 industrial_2010 industrial_2005 industrial_2021 labour_force_historical employed_monthly activity_rate_monthly employment_rate_regional unemployment_rate_historical --out qa_group1.json
python audit_istat_s04.py --base WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip --families unemployment_rate_monthly unemployed_monthly resources_uses_quarterly gdp_quarterly national_accounts_employment_quarterly production_value_added_annual --out qa_group2.json
python audit_istat_s04.py --base WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip --families value_added_territorial gdp_territorial --out qa_territorial.json
```

| Exact report | Positions | SHA256 |
| --- | ---: | --- |
| [Group 1](s04_qa/qa_group1.json) | 1767556 | 6bd362390c1422f2f34820ee49f5e99b858bcfb7f37bcf858b2f520f295b49a6 |
| [Group 2](s04_qa/qa_group2.json) | 1927585 | b0bb5181aa02d8b4ec64d74081260d8beb7ae4e9061d60952ed6608c37b66443 |
| [Territorial](s04_qa/qa_territorial.json) | 355612 | d9eed2d23611610f89b8182c2b109cc4606711a420e16b057090f6df5a5add22 |

All three original QA report bytes verified by local Git blob identity before publication. Nine historical .xls files in the two original archives already acquired, but individual sheet/value extraction not yet completed; xlrd unavailable locally. Do not mark historical S04 complete or infer comparable SEC95/SEC2010 values. Next: inventory historical workbooks and reconcile exact semantics; common macro native-source model retaining attributes, units, series, revision, classification, source lineage and analytical selection; later additive real SQL. Main checked at `c1e7e1ee0607fbae1901d8ba59e99ad0962fb431`; isolated MASE 069 collision still pending reconciliation. No main edits, new migration, source publication or SQL gate in this checkpoint.
