# Eurostat macro originals — S03 + structural S04 audit (R3, 2026-12-05)

**Status:** selected Regional Income and HICP originals and metadata verified (S03). Complete physical/native structural profile verified (S04 structural gate), semantic reconciliation and normalization still pending. Oil refresh inputs are comparison-only under the existing Category 1 identity.

## Original pins and actual replay

Final archive `WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip`, 74,878,857 bytes, SHA-256 `55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1`. CRC PASS; 19 members, 16 unique original objects (8 TSV.GZ and 8 SDMX XML); receipt/manifest equality and all raw object sizes and SHA verified. Owner self-test and 16/16 live requests PASS. R1 archive SHA `f1b64c7eff1a96b2fdae16529cfa55556ae800b5870060eb86dfb7bec19722e8` contains the same eight data receipts exactly; R1 failed metadata requests are historical only. Final R2 archive supersedes R1 for reconstruction. The frozen data receipt digest is `bcf1457e2a91c2bc37aeaa13d642698cda28d9e0bfbf5e80863a924e5ea037d3`. No source refreshed during metadata recovery.

[audit_eurostat_macro.py](audit_eurostat_macro.py) SHA-256 `6f96583964d51cf5f62f6954602cbb778e4a9048095e9a97d649967a8cdf060d`; two full independent matrix audits (first both original archives, second final archive only with pinned data-receipt digest) produced byte-identical [QA report](eurostat_macro_r3_qa.json), SHA-256 `61f531e4605b5587d4c5d07c17abaa69c0165def75dbd1c997f006b3258dd8a9`. Recomputed all 124,228,694 cells, including missing; all 8 owner profiles exactly equal; zero duplicate native series keys within each source, zero unknown dimension codes in referenced exact DSD/codelists, frequency and time axes checked. Full raw flags, exact original tokens, unit counts and published geography/period census retained. No inferred fill of missing values.

| Flow | Numeric | Missing | First–last actual observation |
| --- | ---: | ---: | --- |
| nama_10r_2hhinc | 276008 | 33292 | 2000–2024 |
| nrg_stk_oilm | 7972528 | 2882876 | 2013-01–2026-10 |
| nrg_ti_oilm | 24498556 | 22322090 | 2008-01–2026-10 |
| prc_hicp_manr | 3511040 | 2659348 | 1997-01–2025-12 |
| prc_hicp_midx | 7699058 | 2893942 | 1996-01–2025-12 |
| prc_hicp_minr | 22578262 | 14603358 | 1996-01–2026-11 |
| prc_hicp_mmor | 3706469 | 2659319 | 1996-02–2025-12 |
| prc_hicp_mv12r | 3315923 | 2616625 | 1997-12–2025-12 |
 
Regional income and HICP only: 66,552,644 native positions, 41,086,760 numeric and 25,465,884 missing. HICP alone 40,810,752 numeric positions. Oil refresh only: 32,471,084 numeric positions, not added to Category 4. Combined raw numeric 73,557,844. Counts are not final deduplicated SQL facts. Regional income annual national IT has 2000–2024 data, DE/FR/ES 2000–2023; all 390 geo codes preserved. National study geo coverage is not the coverage of every region/indicator. Units MIO_EUR, MIO_NAC, EUR_HAB, MIO_PPS_EU27_2020, PPS_EU27_2020_HAB, directions BAL/PAID/RECV and 13 national-account items distinct. Net disposable income B6N/BAL is a core candidate, not an instruction to drop all other source measures.

## HICP diagnostic and scope

[compare_hicp_all_items.py](compare_hicp_all_items.py) and [diagnostic output](hicp_all_items_r3_qa.json) (SHA-256 `4e1b5c5783af4ccc5935549ad10685c0aeaa9b6b8a0a723ce3f2a4f5f532cb9f`). Old `coicop` / COICOP v6.3 uses CP00 for all-items, successor `coicop18` / COICOP18 v3.2 uses TOTAL. Compare only same native unit, country, month and all-items concept for IT/DE/FR/ES; not a classification concordance or proof of equivalence. 
| Old flow | Common numeric | Equal numeric | Equal numeric and flag | Max absolute difference | Study 2019–2025 differing values / 336 |
| --- | ---: | ---: | ---: | ---: | ---: |
| prc_hicp_midx | 1440 | 1117 | 877 | 0.05 | 75 |
| prc_hicp_manr | 1392 | 1052 | 827 | 0.2 | 68 |
| prc_hicp_mmor | 1436 | 1057 | 831 | 0.3 | 78 |
| prc_hicp_mv12r | 1348 | 1234 | 989 | 0.1 | 28 |

Keep old I96/I05/I15 and new I15/I25 bases as distinct scopes; rate units RCH_A/RCH_M/RCH_MV12MAVR separate. No rounding-based equivalence, cross-classification splice or double-counting. Same date/unit/code alone is not a sufficient semantic key. Future analytical view can select one documented classification/measure per question; preserve original snapshots and flags. All five HICP series sets acquired. No final S05 claim.

## Remaining and replay

```sh
python audit_eurostat_macro.py --archive WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip --out audit.json --workers 2
python compare_hicp_all_items.py --archive WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip --out hicp.json
```

Compare SHA pins to committed QA. Optional --prior R1 for historical receipt comparison, not required for reconstruction. Final archive private release publication PASS; asset 837489279, release 470496204, owner fresh readback and reviewer API digest MATCH. [Publication](eurostat_macro_publication.json); retain exact local archive, no new Eurostat metadata/data download needed for selected scope. ISTAT sources already published. Oil exact old/new cell comparison still pending, frozen 017/018 and certified source remain authoritative. Current import numeric count differs +112,914 and stock +37,915, not counts of new facts (revisions and missing transitions still to classify). Next scope: traffic and tourism source collection, common macro model, semantic normalization, rights and real SQL. Main checked `de07205072bb3dde8b527309538644fbf6e59f98`; no migration or main edits. Isolated MASE 069 conflict still pending reconciliation. Category-wide P01–P07/B01–B06 distinct.
