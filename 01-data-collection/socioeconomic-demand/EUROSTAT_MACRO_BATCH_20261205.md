# Eurostat macro batch — selected sources and reuse (2026-12-05)

**Status:** source assessment complete; acquisition staged, not yet executed. ISTAT Economic Controls remains S03 (18/18 selected flows, nine historical documents). Normalize all three macro datasets using one compatible source-native model after profiling. Main checked at `357464da14090fb17ab630e6be3942b993e4415e`; no main changes or migrations in this batch. Reconcile isolated MASE 069 numbering before new SQL.

## Selected original data flows

Request each entire official TSV.GZ and its SDMX dataflow/DSD/codelists, all published geographies, periods, units and classifications, no analytical filter. 1970 lower acquisition horizon; no artificial upper limit. Source dates below are catalogue observations, not verified raw-file coverage.

| Scope | Code | Catalogue context |
| --- | --- | --- |
| Regional household income | [nama_10r_2hhinc](https://ec.europa.eu/eurostat/databrowser/product/page/NAMA_10R_2HHINC) | Annual, 2000–2024; all NUTS codes, ESA items, direction and units |
| HICP historical indices | [prc_hicp_midx](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_midx) | ECOICOP 1, 1996–2025, archived |
| HICP historical year-on-year rates | [prc_hicp_manr](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_manr) | 1997–2025, archived |
| HICP historical month-on-month rates | [prc_hicp_mmor](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_mmor) | 1996–2025, archived |
| HICP historical moving 12-month average rates | [prc_hicp_mv12r](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_mv12r) | 1997–2025, archived |
| HICP current indices and rates | [prc_hicp_minr](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_minr) | ECOICOP 2, bases 2025=100 and 2015=100, historical back series and current periods; inspect actual flags |
| Oil imports revision probe | [nrg_ti_oilm](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | refresh only; catalogue shows 2026-12-03 update after certified vintage |
| Oil stock revision probe | [nrg_stk_oilm](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm) | refresh only; compare to frozen vintage, no new Category 4 fact copy |

Eurostat [HICP information](https://ec.europa.eu/eurostat/web/hicp/information-data) confirms ECOICOP2 from January 2026, old ECOICOP archived and frozen. [SDMX API guidance](https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/data-query) and [structure queries](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/structure-queries). Preserve full native time axes, flags, original tokens and codes. No index rebasing or rate computation as source facts. HICP v1/v2 overlap must be reconciled by documented classification and base, not simply UNION/sum. Regional income units (totals/per capita/PPS), ESA direction and NUTS vintage cannot be equated to GDP or household consumption expenditure. Do not copy regional electricity, vehicle affordability or other category facts. NUTS geography codes retain original labels/classification metadata; no guessed boundaries.

## Acquisition

[collect_eurostat_macro.py](collect_eurostat_macro.py): eight data codes, sixteen data/metadata requests; standard-library Python 3.11. Full unfiltered API TSV compressed responses and referenced structure metadata. No replacement of published originals; resumable SHA-pinned raw cache, explicit zero vs missing and qualifiers, native-series uniqueness, header/period/row width checks, full position census, four-country period coverage summary, metadata identity/DSD/codelist checks. Requests sequential; stop new requests on 403/429; per-object cap 250 MiB and per-matrix cap 150m cells; record failures explicitly rather than infer completeness. Original compressed bytes kept; no transformation or DB load. Exact source local SHA-256 `d79db317f11b00b8e1dadf31b389ea8699d9c79b16cebda135f67a7d928b1e66`, Git blob `eb07a61f35432c91cba18a60aee7ca5115f04f59`. Local fixture self-test PASS: valid TSV/flags, duplicate series/wrong frequency/bad token/row width/duplicate period/non-gzip rejection, structure identity/DSD/codelist rejection, host guard. Direct Eurostat API DNS failed in reviewer environment; live response, metadata conventions and complete profile still need owner run. Return cumulative evidence even if partial. No S03 claim until independent archive review.

## Reuse and integration

Oil controls use the original Category 1 source ID and exact view `wds.v_oil_supply_all_observed`, not another physical source. See [reuse contract](oil-stock-import-controls/REUSE_SCOPE_20261205.md). New oil snapshot files are comparison inputs only; if same SHA reuse existing original, if changed evaluate revision under the original Category 1 identity before additive certification. Never reload the complete 32,320,255 certified observations into a second source. No changes to frozen database build or migration 017/018. Traffic and tourism remain separate acquisition tasks.

## ISTAT publication in the same owner intervention

Publish the two previously audited ISTAT S03 archives, without overwrite, to private release `cat4-istat-controls-s03-20261205`, tag anchored to acquisition audit commit `2680384bc2aab5c507e3816d136213d5b9d82805`. Expected input SHA pins are in economic-controls/S03_ACQUISITION_R4_20261205.md. Owner fresh remote readback and API digest verification required. No claim that these assets are already published. This publication does not certify normalized macro facts.

## R2 metadata recovery — 2026-12-05

Owner archive SHA-256 `f1b64c7eff1a96b2fdae16529cfa55556ae800b5870060eb86dfb7bec19722e8` (11 members), CRC, receipt/manifest equality and all eight raw SHA/size checks PASS. Eight full data responses succeeded; all eight metadata requests failed HTTP 400. Owner profiles total 124,228,694 physical TSV positions, 73,557,844 numeric and 50,670,850 missing. These are native position counts, including overlapping HICP families and oil refresh probes, not final facts. Independent full TSV reparse pending.

| Code | Numeric | Missing | First observed | Last observed |
| --- | ---: | ---: | --- | --- |
| nama_10r_2hhinc | 276008 | 33292 | 2000 | 2024 |
| prc_hicp_midx | 7699058 | 2893942 | 1996-01 | 2025-12 |
| prc_hicp_manr | 3511040 | 2659348 | 1997-01 | 2025-12 |
| prc_hicp_mmor | 3706469 | 2659319 | 1996-02 | 2025-12 |
| prc_hicp_mv12r | 3315923 | 2616625 | 1997-12 | 2025-12 |
| prc_hicp_minr | 22578262 | 14603358 | 1996-01 | 2026-11 |
| nrg_ti_oilm | 24498556 | 22322090 | 2008-01 | 2026-10 |
| nrg_stk_oilm | 7972528 | 2882876 | 2013-01 | 2026-10 |

[Official Eurostat structure-query contract](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/structure-queries) supports none, children and descendants for dataflow, not all. R2 replaces only structure URL with dataflow/ESTAT/{CODE}?references=descendants, requesting DSD, codelists and concepts. No data URL changes. Local full self-test plus simulated metadata recovery using the actual owner cache passed: exactly eight structure requests, all prior eight data receipts unchanged, 16/16 simulated response census and archive CRC. No live verification from reviewer (DNS failure). Owner must run R2 against same cache. Do not reacquire successful original data. See [R2 QA](eurostat_macro_r2_qa.json).

ISTAT private release 470401749, assets 837055063 and 837057899, owner fresh readback PASS and independent GitHub API digest MATCH. [Publication manifest](economic-controls/publication_s03.json). No repeat publication required. No reviewer independent remote binary download. Main checked `28282dec9608a8da31525449a333243339d9a28a`; no migration or main edits. Oil refresh counts differ from certified 2026-11-22 source; exact cell/revision diff pending, do not insert delta counts as new facts.

## R3 final acquisition and structural audit

16/16 live requests, final archive hash/CRC and all raw pins verified, two complete offline audits byte identical; [R3 evidence and instructions](EUROSTAT_MACRO_R3_20261205.md). Supersedes R2 pending metadata status. Final archive release still pending; R1 not required for rebuild.
