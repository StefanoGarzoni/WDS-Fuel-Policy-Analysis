# Discrepancy register — charging-infrastructure

**S09 defined CSV scope; retained source anomalies and limitations.**

| ID | Known risk / evidence | Decision |
| --- | --- | --- |
| EAFO-001 | Legacy estimated point counts through 2019 versus AFIR series from 2020 | Preserve methodology; do not splice without a documented bridge. |
| EAFO-002 | Point, connector, station and pool are different units; AC/DC power classes differ | Retain source units and exact bounds; do not infer power totals from nominal classes. |
| EAFO-003 | Historical graphs, current comparisons, EU aggregates and overlapping breakdowns may repeat observations | Preserve chart/vintage identity; resolve duplicates only after source reconciliation. |
| EAFO-004 | HDV subset has location eligibility criterion (at least one point with theoretical output >=350 kW), shared LDV/HDV categories; historical HDV series not initially envisaged | Separate scope; no additive or historical assumption. |
| EAFO-005 | Reference dates vary by page, country and dataset; webpage update label is not an observation period | Capture exact titles, reference text, source retrieval timestamp and revision; no automatic latest-month assumption. |
| EAFO-006 | Eco-Movement and other third-party inputs; reuse rights unverified | Capture legal metadata and attribution; no blanket CC BY assertion for chart data. |
| EAFO-007 | Browser-rendered charts; reviewer DNS failure and alternate binary fetch failure | Owner R1 capture succeeded partially; direct R2 CSV recovery completed documented scope. |
| EAFO-008 | AFIR tracker mixes fleet and infrastructure reference periods and target values | Preserve actual/target and separate time basis. |
| EAFO-009 | First owner capture stopped before navigation: Playwright 1.65.2 AttributeError on builtin response callback | R1 normal Python callback with stable identity for registration/removal; original failure reproduced and synthetic event lifecycle tested with local Chromium/Playwright 1.57.0. Owner R1 rerun passed callback stage; acquisition separately rate-limited. |
| EAFO-010 | R1: 22 page navigation HTTP 429 errors, many empty rendered charts; 250/303 declared CSV URLs not acquired | Recover only missing official URLs serially, respect Retry-After, stop on persistent rate limit. Empty chart is not zero or source absence. |
| EAFO-011 | Original CSV labels contain mojibake (e.g. â‰¤); runtime labels render ≤ | Preserve byte-exact original; validate reversible label decoding, not silent value changes. |
| EAFO-012 | Latest Q4 2026/annual 2026 points may be partial; target page cites different fleet and infrastructure dates | Preserve precise reference labels and metadata. No completed-year inference. |
| EAFO-013 | R2 all 34 infrastructure pages, 466/491 declared CSV URLs; 25 repeated HTTP 404s (14 HDV, 11 comparison other-graphs), no EU aggregate tracker CSV config | Freeze explicit missing URL census; do not substitute zero, alternative comparison vintages retained separately. |
| EAFO-014 | AFIR growth text says year-over-year; values match adjacent quarter in 1,790/1,790 cases, same-quarter previous year only 17/1,584 | Keep original values; map metric to verified QoQ, retain discrepancy flag. Legacy YoY 206/206. |
| EAFO-015 | EU27 2019 legacy total 133,947 vs 159,022 sum of 27 country values, residual -25,075 | Preserve both, no arbitrary correction. Other 33 complete aggregate comparisons agree; 30 partial not asserted reconciled. |
| EAFO-016 | Target kW scale inconsistent with approximate fleet formula comparison: all 27 values exceed companion fleet formula by >100x, distinct scope/vintage may contribute | Keep original token and unverified-scale unit; not actual kW, no inferred scale conversion or actual power. |
| EAFO-017 | Comparison dates conflict (page header September 2026 vs chart October); map Italy values 70,039 total and 14,555 DC match 2025 Q4, not 2026 Q4; HDV comparison different vintage | Keep undated comparison/map records and explicit flags; no time-aligned merge. |
| EAFO-018 | Hydrogen ratio comparison column named Austria; companion car/van filename M1 N2 vs page M1 N1 | Preserve exact source label, flag; no unsupported semantic repair. |
| EAFO-019 | Identical CSV bytes at distinct URLs (470 occurrences, 436 hashes) | One snapshot per byte hash, separate source documents keyed by URL + SHA; never discard country-specific blanks. |

| EAFO-020 | Legacy 33/272, quarterly 44/1,904, annual AC 52/714 and DC 81/952 positions blank | All 34 area files acquired for these families; coverage is not complete numeric coverage. Keep NULL; derived total NULL if either AC/DC is missing. |
| EAFO-021 | Windows SQL DDL hashes differ from Git LF bytes | Verified all three CRLF hashes exactly, same canonical content; runner pins LF-normalized SHA-256. No DDL change required. |

[Infrastructure](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure) · [FAQ](https://alternative-fuels-observatory.ec.europa.eu/general-information/frequently-asked-questions) · [HDV announcement](https://alternative-fuels-observatory.ec.europa.eu/general-information/news/new-public-hdv-recharging-infrastructure-data-now-live-eafo).

**R3 open:** new official HDV and AFIR workbook links and Q1 2024 actual power table located; compare their native period/units/geography against R1/R2 only after acquisition. Do not use an alternative publication to fill missing original CSVs without proven equivalence. See [R3 recovery](gap-recovery/README.md).
