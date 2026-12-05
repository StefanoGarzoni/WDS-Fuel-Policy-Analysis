# S03 selected acquisition — ISTAT Economic Controls (R4, 2026-12-05)

**Status: S03 selected original scope acquired and verified offline; S04 full source profiling pending.** R3 owner runner returned 2, but all five HTTP downloads succeeded and passed raw response validation. Four strict range checks rejected valid responses because the service returned months in the following calendar year. Do not retry these requests or discard any original. R4 uses actual returned months and native identities to reconcile overlap, not presumed query bounds.

## Immutable input pins

| Archive | SHA-256 | Bytes |
| --- | --- | ---: |
| WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip | `66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47` | 38,172,796 |
| WDS_CAT4_ISTAT_EMPLOYMENT_R3_20261205-150811_EVIDENCE.zip | `8c7dc01c3ab51149c9fcff9ecd614ec3a845cf4eea9d0b4c43d111f60736fb74` | 1,984,285 |

Both ZIP CRCs, receipt/manifest equality, all 47 successful raw SHA/size identities and raw inventory independently verified by [audit_employment_r4.py](audit_employment_r4.py). 750,573,306 original raw bytes across 47 objects: catalog, DSDs, 17 unpartitioned data responses and five employment-rate responses, nine historical documents. Private release publication PASS (2026-12-05); [publication manifest](publication_s03.json), owner fresh readback and reviewer API digest verified; preserve both complete input archives and their local caches. No additional download needed for the selected 18 flows. This is not absolute coverage of every possible ISTAT economic indicator, nor final fact deduplication.

## Employment-rate reconciliation

| Requested start | Actual first | Actual last | Native positions | Identical repeats from preceding windows |
| --- | --- | --- | ---: | ---: |
| 1970-01 | 2004-01 | 2009-12 | 84960 | 0 |
| 2009-01 | 2009-01 | 2014-12 | 84960 | 14160 |
| 2014-01 | 2014-01 | 2019-12 | 84960 | 14160 |
| 2019-01 | 2019-01 | 2024-12 | 71640 | 14160 |
| 2024-01 | 2024-01 | 2026-10 | 11900 | 6840 |

Flow IT1, 150_872_DF_DCCV_TAXOCCUMENS1_1, 1.0; dataset identity and native dimensions verified on each actual XML. Seven series dimensions, including EDITION. The XML native key is all seven sorted dimension/code pairs plus TIME_PERIOD, not query window. Exact original value token, series attributes and observation attributes compared on all overlapping keys. 338,420 physical observation positions, 49,320 equal repeats, zero conflicting overlaps or within-response duplicate native keys; 289,100 distinct observation keys, 1,180 series, 59 editions, 20 series per edition. Each series has a contiguous prefix of the 274 months starting January 2004; all 20 series within each edition have equal month coverage; edition 2026M12G2 reaches October 2026 (274 months). No missing values in these five responses. Preserve every physical reference in subsequent normalization. Do not sum editions or treat the 59 revisions as independent contemporaneous economic observations. Underlying dates are observed periods, not publication dates. No additional month invented. Compare other flows with their own dimensions; same counts do not imply identical scopes.

## Reproducible gate

```sh
python audit_employment_r4.py --base WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip --delta WDS_CAT4_ISTAT_EMPLOYMENT_R3_20261205-150811_EVIDENCE.zip --out qa.json
```

Actual two full independent runs on both pinned archives produced byte-identical [QA](r4_acquisition_qa.json), SHA-256 `8f34602bb18460c8fd8a757976dbbd7044c7d309deaa909463c67f5b49c4c509`. Audit script Git blob `29db0d12778d51216015017588c0c71547d7884e`, SHA-256 `41d3e523711f2de067d98c10529d72ad96e8b6034bfd808e9bdb0451cba0dd36`. 18/18 targeted flow data acquired, 9/9 historical documents. Baseline 4,050,753 SDMX native positions (prior owner profiles, raw integrity rechecked, not yet independent full parse) plus 289,100 deduplicated employment-rate observations = 4,339,853 positions after this one delta dedup; 4,389,173 physical SDMX positions before it. This is not the final unique economic fact count. All source metadata, native codes and vintage attributes, historical XLS tables, rights and cross-flow equivalence require full S04–S05 review. No DDL or SQL certification.

## Integration guard

Main checked at `357464da14090fb17ab630e6be3942b993e4415e`. Main now contains 069_fuel_excise_rates.sql, 070_sanction_energy_provisions.sql, 071_news_events.sql and 072_official_press_monthly_view.sql. Existing isolated branch 069_fuel_demand.sql is the exact previously certified MASE DDL, not the current main 069. **Numbering collision explicitly pending reconciliation before any merge or next SQL integration.** Do not overwrite any existing migration or apply duplicate numeric prefixes; choose the next free number at reconciled main, preserve MASE DDL bytes, update paths and test combined schema. No main modifications in this checkpoint.
