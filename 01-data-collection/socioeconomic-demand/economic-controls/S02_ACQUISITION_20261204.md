# S02/S03 acquisition plan — ISTAT Economic Controls (2026-12-04)

## Scope and overlap audit

Source ID SOCIOECONOMIC_DEMAND__ECONOMIC_CONTROLS. Main checked at d173156968dd85803712bc2b99265874a11e0c21; work branch baseline 0958395da9fdeb53f646d76d3dfda4d624bf0525, 069 MASE certification retained. Full repository tree and source registry reviewed: macro_controls is a logical candidate, not an existing deployed fact table. Build a reusable native-series/key model for economic controls, Eurostat regional income and HICP, preserving original measure, unit/base, geography classification, frequency, seasonal adjustment, sector, sex/age and methodological vintage. All dimensions/attributes and physical source locators must survive profiling before DDL. Reuse shared 001 source/snapshot identity. Do not copy income, inflation, tourism, traffic, fuel consumption, electricity, prices or ACI vehicle facts. Current national GDP and resources/uses, historical GDP and territorial GDP can overlap: acquire originals and compare full native keys, do not treat dataflow ID alone as economic identity; no automatic summation or stitching. Current and old labour-force definitions (pre-2021 regulation vs newer) and production index bases (2005/2010/2015/2021) are distinct vintages. Later review native DSD, series dimensions, code labels and semantic equivalence before selecting analytical series. No new numbered DDL, no modifications to main.

## Selected originals

Official SDMX 2.1: https://esploradati.istat.it/SDMXWS/rest/ ; documentation https://www.istat.it/classificazioni-e-strumenti/web-services-sdmx/ ; open data https://www.istat.it/dati/open-data/ . Candidate IDs from https://datiistat.it/alldataflows (discovery only; not a data source); verify exact IDs, version, agency and DSD against live official catalogue. Eighteen targeted subflows, full available selected subflow rows requested from 1970 without upper year cut-off. Italy national, published territorial data and published disaggregations within selected subflows. France/Germany/Spain harmonized controls are a later complementary scope, not fabricated by ISTAT. Current releases and actual observation coverage only after retrieval. Additional official catalogue matches/gaps evaluated after initial profile, including annual GDP and old industrial production outside selected bases if material. No claim of exhaustive 1970 history.

| Family | Dataflow IDs |
| --- | --- |
| Industrial monthly indices | 115_333_DF_DCSC_INDXPRODIND_1_6, _1_1, _1_4, _1_5 (2021, 2015, 2010, 2005 bases; complete IDs in runner) |
| National quarterly GDP and resources/uses | 163_184_DF_DCCN_PILQ_1, 163_156_DF_DCCN_SQCQ_1 |
| Annual production/value added | 92_1225_DF_DCCN_ANA1_1 |
| Territorial GDP and value added | 93_498_DF_DCCN_PILT_1, 93_1227_DF_DCCN_TNA1_1 |
| Labour monthly counts | 150_875_DF_DCCV_OCCUPATIMENS1_2, 151_877_DF_DCCV_DISOCCUPTMENS1_1 |
| Labour monthly rates | 150_872_DF_DCCV_TAXOCCUMENS1_1, 151_874_DF_DCCV_TAXDISOCCUMENS1_1, 150_876_DF_DCCV_TAXATVTMENS1_1 |
| Regional employment rate | 150_915_DF_DCCV_TAXOCCU1_4 |
| Historical labour force/unemployment | 150_1190_DF_DCCV_FORZLV1_UNT2020_7, 151_1193_DF_DCCV_TAXDISOCCU1_UNT2020_8 |
| National accounts employment | 163_88_DF_DCCN_OCCQSEC2010_1 |

Two historical publications: [National accounts 1970–2010](https://www.istat.it/tavole-di-dati/conti-economici-nazionali/) (15 Apr 2011; SEC95, current/previous-year prices and chained 2000 reference); [labour input](https://www.istat.it/tavole-di-dati/monte-ore-lavorate-per-la-produzione-del-pil-anni-1980-2010/) (21 Jun 2011; employment 1970–2010, hours 1980–2010). Download both exact official ZIPs and seven associated PDFs (indices, methods, glossaries, additional material). Historical archive index identifies printed missing/small/zero tokens and rounding; preserve each native token and definition, never zero-fill. Other tables contained in originals are retained raw, selected facts decided after profiling. Actual ZIP bodies not accessible via web review; direct live run required. Historical data terms and attribution to be reviewed before publication.

## Acquisition and safety

[collect_istat_controls.py](collect_istat_controls.py), Python 3.11 standard library only. Exact official catalog, DSD references/codelists, GenericData response and archived files by SHA; URL/accept receipts, response metadata, actual retrieval time, XML observation/series/period census and ZIP member inventory. One connection at a time; at least 16 seconds between API requests (including after fresh start), stop further API work on 403/429; no blind retries. ISTAT documents five queries/min/IP and potential 1–2 day block. Do not run another SDMX collector concurrently. Limit 200 MiB/object and 1 GiB unique raw, explicitly partial on missing data/metadata. Same URL+Accept verified cache avoids repeated downloads; no cache overwrite of verified originals. Full scope and physical/semantic dedup after evidence. No normalization, DDL, S03 completion or S09 claim.

```sh
python collect_istat_controls.py --self-test
python collect_istat_controls.py --out WDS_CAT4_ISTAT_CONTROLS
```

Source review complete and script staged; fixture self-test included but not executed by reviewer, live official API DNS failed in reviewer environment. Owner run needed to verify actual endpoint/media type, subflow and DSD response, file contents and coverage. Keep the output cache, return the single evidence ZIP even if partial. No local-only raw dependency will be accepted at certification. Source archive publication and actual SQL deferred until reviewed acquisition and normalization.

## R2 Windows file ownership fix (2026-12-04)

Owner initial runner SHA check passed; self-test stopped at temporary directory cleanup with WinError 32/267. `ET.iterparse(path)` implicitly opens a file; early rejection of malformed/non-SDMX input can retain it in the exception traceback. R2 opens XML inputs explicitly in context managers (both tree and streaming paths). Self-test now retains five invalid-input exceptions and immediately renames/unlinks each fixture. Exact catalog/profile/selftest function bytes matched locally tested snippet Git blob 58ec1197712c128761e8f8d29cf05b3511103e5b. Local Python 3.13.5 Linux fixture tests passed; explicit tracked handle closure 6/6 including five invalid inputs with retained exceptions. Full Windows Python 3.11 retry and live acquisition still pending. No bypass of validation, no changed target flows, no network requests reached in initial attempt. MASE evidence publication was not reached. Main checked at d173156968dd85803712bc2b99265874a11e0c21; no changes to main or canonical DDL.

## R2 acquisition checkpoint (2026-12-04)

Windows self-test PASS. Initial run 9/18 SDMX flows acquired, network interruption affected remaining requests and MASE publication. Second run reused verified cache and recovered 8 additional flows; 18/18 official catalog identities verified, 17/18 data responses, 9/9 historical documents, 42 unique raw objects (707,228,435 bytes). Archive `WDS_CAT4_ISTAT_CONTROLS_20261204-204422_EVIDENCE.zip` (38,172,796 bytes), SHA-256 `bf78d9ba841093cb212083d150d0b4dec79a269b8bd5f0b5b7861a287176aabe`. Reviewer independently verified all 42 successful receipt hashes, sizes and decompression CRC, no unreferenced raw files, receipt and manifest equality, both nested historical ZIP CRCs. Owner manifest profiles count 4,050,753 SDMX observation positions across 45,289 series (54,682 missing value positions); these are native positions, not deduplicated facts. One remaining failed data request: `150_872_DF_DCCV_TAXOCCUMENS1_1` employment rate monthly, read timeout. DSD and catalog already present. Retry using the existing pinned runner and verified cache, no need to reacquire the successful responses. Full profile, coverage gaps, semantic overlap and SQL not certified. Main checked at cfd19efe648ad9df3a30c8f2501c96561730a709, advanced since prior check; no new migration or main edits here. MASE full evidence asset 833685511 now verified, separate from ISTAT.
