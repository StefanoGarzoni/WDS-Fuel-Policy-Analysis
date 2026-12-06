# Category 4 — historical macro normalization and Eurostat native matrix proof (2026-12-06)

**Status:** partial S05 normalization and full selected Eurostat lossless representation proof. No SQL Server execution, numbered migration, new S09, or claim of complete historical/semantic normalization. Previous owner evidence checkpoint 6099ef71c300b32ca244515be8899f2e53750432 remains authoritative.

## Historical GDP and labour selected tables

[prepare_historical_macro.py](prepare_historical_macro.py) (Python 3.11+ standard library), Git blob b523db29bf378bcb81a7dcf6c3c1140b2bc73450, SHA256 b5023e415d9eddb72d7a5588954a478d08b713a9aed2ba68b7a204caa4e0b1ce. Actual two executions on owner evidence SHA 87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda produced byte-identical historical_macro_cells.csv.gz (509836 bytes, SHA 373128d7774b8add0ce01b249a1c1ee51496baec70412fec6f60395c84f459d6) and [QA](historical_macro_qa.json) SHA cc4c8bd88f60def2f94abe36556fe449a5fcbc26590846d0eb32eb04cc0eeff6. Exact serialized readback of every row; all coordinate identities unique. Historical BIFF8 original member hashes and cells validated in prior owner gate; no new local legacy-workbook reparse.

| Scope | Numeric in scope | Published missing | Out-of-scope raw zeros |
| --- | ---: | ---: | ---: |
| April 2011 accounts, selected GDP and occupation | 13281 | 4589 | 0 |
| June 2011 labour, twelve measure sheets | 17094 | 0 | 1110 |
| Total | 30375 | 4589 | 1110 |

36,074 physical measure cells: 18,204 June labour (12 tables x 37 activity rows x 41 years); 17,220 April occupation (6 tables x 70 activity rows x 41 years); 650 April GDP evidence positions. Includes original titles and labels, scope, physical coordinates, parent/workbook SHA, exact binary64 and round-trip decimal representation, original number format; no claim that printed precision or scientific decimal precision equals binary representation. Native missing tokens '....' and '..' remain missing, not zero. Pre-1980 hours marked outside_published_scope with literal zero retained. A primary_reference flag identifies the chosen source row; it does not override state. All analytic value selection must require state=numeric.

### GDP

T1 and T1.1 form the primary reference for 243 valuation/year keys (242 numeric and one published missing for previous-year prices 1970). Additional evidence rows t2 and t18–26 retained. Current, previous-year-price, chain-reference-2000 and each explicitly reported percentage-change scope kept separate. Original millions of euro from 1999, millions of eurolire beforehand, percentages separate; no implicit currency conversion or splice into SEC2010. On 407 alternate comparisons, 12 equal and 395 different; absolute max differences current 0.005, previous 0.00493, chain 0.000005 in the source unit. This is compatible with differing reported precision but not a proof of exact equivalence or permission to round away values. Preserve all original variants; choose t1/t1.1 as coherent primary source for this candidate analytical scope. No derived growth as original fact.

### Labour

Actual comparison of national total row for employed and labour units, separately employee/self-employed/total, 41 annual periods each, 246/246 exact equal decimal values across April and June publications. Candidate equivalence limited to these total rows; all source locators preserved; no automatic equivalence for sector labels or different classifications. Keep April and June native source scopes distinct; later explicit analytical selection can avoid duplicate totals. Other economic tables and historical tourism still require reviewed table-level selection and semantic reconciliation.

Replay:
```sh
python prepare_historical_macro.py --evidence WDS_CAT4_S05_20261206-104802_EVIDENCE.zip --out historical_macro
```

## Eurostat 11 non-oil matrices — lossless storage prototype

[prepare_eurostat_native.py](prepare_eurostat_native.py), Git blob be256a9125d62d79e58672755b70bffa77923d8f, SHA256 e4337fad759bd6faac364c6ee8d8bb379d256db9f5b90f4437c3f14bc2281640. Exact data and DSD snapshot bytes pinned and checked, including regional nights metadata in R1 and its data in R2; original metadata and data archive pins separate. For every flow, first line is header with source identities, native dimension order, raw axis and axis name; each following record is [original TSV row ordinal, exact series key, ordered runs]. Each run [length, original cell token] spans consecutive positions on that original axis only; no sorting, imputation, merging of non-identical whitespace/flags or conversion of missing to zero. Decoder rejects invalid bounds, bool/negative/zero counts, non-string token and short/overlong axis. [Fixture tests](test_native_matrix_codec.py) actual 7/7 PASS. Source structural/numeric/DSD validation established in preceding S04; codec tests do not replace it.

| Metric | Actual |
| --- | ---: |
| Original matrices | 11 |
| Native series rows | 364572 |
| Numeric positions | 42615214 |
| Missing positions | 27302508 |
| Total positions | 69917722 |
| Numeric identical-token runs | 35638438 |
| Missing identical-token runs | 405782 |
| Total runs | 36044220 |
| Compressed JSONL export bytes | 90483548 |

All 11 actual matrices independently encoded and decoded twice. Exact original header/series/axis/cell tokens reconstructed in source order; normalized matrix fingerprint matches full readback per flow. Matrix fingerprint normalizes BOM and line terminators to UTF-8/LF, not a byte claim about original compressed source files (unchanged raw SHA pins). Both complete runs generated byte-identical 11 gzip files and [QA](eurostat_native_matrix_qa.json) SHA 9cbbab1cd2b1b8821daa637a0f8faaaf9ca08087bee77ca2765afe9a14ab27a6. No unknown source format invented. Native regional year axis with month dimension retained; no implicit monthly total expansion. All source classifications and base units intact. These are native matrix physical positions/segments, not a count of deduplicated analytical facts.

Storage design decision candidate: missing runs reduce 27,302,508 missing positions to 405,782 exact runs (~98.51% fewer segments). All-token RLE yields ~48.45% fewer segments vs cell-by-cell. Numeric-only direct rows + missing runs would require 43,020,996 position/run records. Compare query speed, page/storage size, and reconstructability on real SQL Server before final decision; do not assume JSON or RLE faster. Per-series JSONL is a transport/prototype format, not a deployed schema. No oil matrix duplication. Actual new oil sparse delta was handled in previous gate.

Replay:
```sh
python test_native_matrix_codec.py
python prepare_eurostat_native.py --macro WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip --traffic WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip --delta WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip --out native_matrices
```
Original inputs pinned within runner; optional --flows selects a subset for bounded replay, not full-gate status unless all eleven present. Generated data are reconstructible from originals, not canonical local-only dependency. Macro originals already published; traffic/tourism and owner evidence publication remains pending with rights/scope disposition. Do not publish marked ANAS PDFs before rights clarified. Compressed byte identity checked within same local environment; for differing gzip implementations the normalized matrix SHA is the semantic roundtrip invariant.

## Next integration

18 ISTAT macro and five ISTAT tourism SDMX native facts/provenance, exact repeated tourism keys, cross-flow/cross-provider selection, remaining historical tables and traffic document values, MASE/UNRAE overlap and candidate oil SQL overlay remain. Main checked c1e7e1ee0607fbae1901d8ba59e99ad0962fb431; isolated MASE 069 collision still pending. No new migration or main edits. 1/7 category S09. Next actual SQL gate must certify source provenance, reconstructed cells, exact readback twice and conflict rejection, and analytic joins with native scope guards.
