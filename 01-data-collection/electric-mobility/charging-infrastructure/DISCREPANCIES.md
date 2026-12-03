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

## R3 findings (2026-11-30)

| ID | Evidence | Decision |
| --- | --- | --- |
| EAFO-022 | HTTP 429 stopped R3 after 32 objects; 42 newly declared CSV candidates not attempted and 13 HTML pages not acquired | Keep exact partial archive; bounded continuation, not repetitive full acquisition. Exact 25 historical CSV URLs remain unresolved. |
| EAFO-023 | FAQ workbook April 2026 HDV: 21 countries, 373 pools / 2,405 points / 1,225 stations; 350 kW operational subset | Preserve pool, station, point and publication/grain; not replacement for all missing quarterly CSVs. |
| EAFO-024 | New AFIR workbook 1,229 rows; Italy 2024/25 sums match frozen totals, latest 2026 May partial; fleet workbook 2,147 rows, 271 absent shares, 288 zero shares | Compare equivalent source keys and retain vintages, raw fraction and missingness. |
| EAFO-025 | EU27 inline tracker explicitly reports 27 actual/27 target kW, fleet Q1 2026 and infra May 2026; 0/27 exact target matches to new workbook formula | Preserve both source values; no assumed scale or fleet reconciliation. Q1 2024 actual power table 66/66 ratio checks pass, separate vintage. |

[Detailed handoff review](gap-recovery/HANDOFF_REVIEW_20261130_R3.md). New sources not yet normalized/SQL certified.

| EAFO-026 | Fresh Croatia/Cyprus HDV URLs 404; Greece 429; 53 R4 jobs remain, no new objects | Suspend further direct acquisition; exact attempts and remaining candidates preserved in R4 ZIP. No old CSV gap resolved. |
| EAFO-027 | 1,113 of 1,876 original numeric fleet-share fractions differ at decimal(20,4) | 046 widens existing companion column to decimal(38,20); exact tokens and blank states retained; real SQL regression PASS. |

[R4 / selected extraction review](gap-recovery/R4_AND_EXTRACTION_20261130.md). Other chart/news/PDF extraction remains open.

| EAFO-028 | 143/153 comparable annual workbook / Q4 totals agree; ten residuals (+1 to +31); eight earlier NULL totals have new published class sums | Preserve both vintages, exact residuals and class coverage; no overwrite. |
| EAFO-029 | Q1 2024 actual-power table point counts match 32/32 comparable quarterly totals; Malta 101 vs prior NULL | Keep separate dated original; no inferred component split. |

[Additive S09](gap-recovery/CERTIFICATION_R3_EXTENSION.md) and [exact comparison rows](gap-recovery/recovery_20261130/extension/comparison.json). EAFO-027 resolved; EAFO-028/029 are documented comparison/coverage results, not a closure of the original missing CSVs.

| EAFO-030 | 87 map CSV references in frozen R3 HTML were outside previous chart-only resume; November HDV XLSX link discovered | Comparison complete: zero exact prior URLs, four shared paths, 83 paths absent from prior CSV corpus; no new map bytes. New binary not acquired, no direct HTTP retry now. |
| EAFO-031 | Five news releases have varying registration reporter counts and September Belgium incomplete; June infrastructure geography contextual; July points below June | Keep explicit preliminary vintage, reporter subset, contextual scope flag; no smoothing or full EU registration claim. |
| EAFO-032 | Webinar p31 title per BEV vs legend per EV, date absent; p37 subtitle January vs February chart | Retain printed labels and unknown dates for ratio/operator metrics; no compliance inference. 27/27 p30 counts match workbook. |
| EAFO-033 | 44 PDF pages and 313 numeric paragraph occurrences inventoried; other vehicle/price charts, country prose and unlabelled graphs not fully mapped | Route separate domains, preserve originals and record residual limits. No bar-height estimates or ambiguous price-unit conversion. |

[Residual S09](gap-recovery/CERTIFICATION_RESIDUAL.md): 136 selected observations certified. [Current disposition](gap-recovery/RECOVERY_DISPOSITION_20261130.md). Other acquisition/extraction issues remain open.

## Current supplementary disposition — 2026-12-03

11 renewed HTTP404, 38 cap-deferred routes, 87 map references; no exhaustive recovery claim. French AC has distinct source bytes but identical native values; 217 positions in eleven identical CSVs referenced, not duplicated. [Post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md). Integrated B01–B06 pending.
