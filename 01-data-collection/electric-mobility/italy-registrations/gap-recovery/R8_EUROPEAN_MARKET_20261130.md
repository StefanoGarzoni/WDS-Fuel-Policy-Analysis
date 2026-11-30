# UNRAE R8 — European market comparison (2026-11-30)

**Historical S06 candidate; subsequently certified in [R8 S09](CERTIFICATION_R8.md).** [Current R7 S09](CERTIFICATION_R7.md) · [Frozen contract](recovery_20261130/r8_contract.json) · [R3 original review archive](recovery_20261130/r3/github_review_archive_manifest.json).

## Inputs and selection

Exact private Release 812472192 (89,050,817 bytes); attachment SHA-256, CRC and all 31 member identities verified. Nine already-certified R3/R4 PDF identities. No new raw bytes, dates or snapshots. Seventeen original pages visually inspected; native numeric tokens and coordinates used, no bar-height estimation or OCR. Aggregate is the four major markets excluding Italy, not the EU.

| Family | PDF locators (one-based) | Positions |
| --- | --- | ---: |
| Five markets, BEV/PHEV/HEV shares incl. four-market comparator | c2287c2a p14 (2021), 90416d21 p14 (2022), ee4241fe p14 (2023), ecd32674 p14 (2024), fecbc861 p16 (2025) | 90 |
| Company/private shares and market totals, 2012 | cf624f91 p11 | 15 |
| Company/private shares and printed million totals | 227b92e9 p20 and f9fb3191 p20 (2019 variants), dd513b63 p24 (2020), c2287c2a p28, 90416d21 p28, ee4241fe p28, ecd32674 p28, fecbc861 p30 (2021–25) | 120 |
| CO2 weighted mean g/km and printed year-on-year change | 227b92e9 p36, f9fb3191 p36 (2018), dd513b63 p39 (2019) | 30 |
| Total | 17 pages / 17 blocks | 255 |

240 country positions (IT, DE, FR, ES, GB), 15 aggregate positions. 2012 counts and 2019–25 million-market labels are separate metrics; no conversion to exact counts. Country labels in charts retained; map geography mapped via visually checked country flags, explicitly marked flag_visual rather than native text. Provider ACEA explicit for 2025 EV shares, other EV chart providers not inferred; company charts source varie; 2012 Centro Studi UNRAE; CO2 Jato Dynamics except Italy UNRAE as printed. Protocol not specified for 2018–19 maps.

## Discrepancies

30 range checks for combined electrified shares, 45 company/private sum checks (one 100.1 printed rounding residual), all pass. Five CO2 2019 change checks against displayed 2018/19 levels, with intervals for rounded inputs and changes: France within tolerance; UK 2.3 vs 1.838529%, DE 0.8 vs 0.619675%, IT 3.8 vs 3.206239%, ES 2.0 vs 1.686341% outside tolerance. Preserve all original tokens; comparisons are between report vintages, not same-scope corrections. 2018 map values equal in two PDF variants, not independent measurements. Market volume labels repeat in France 2020 vs 2019 and DE/FR/GB 2025 vs 2024; flag equality, do not assume error. No imputation.

## Schema and QA

Proposed canonical migration 047 creates separate wds.unrae_european_market_observations, reusing composite report-snapshot FK. 035 enforces geo='IT' and cannot faithfully encode foreign countries or countryless comparator. New table preserves ISO-2 where applicable, NULL for exact printed four-market comparator, literal labels/basis/provider, annual period and optional comparison year, source metric and physical token/coordinates. No relaxation of Italian 035 or alteration of 036. Existing 60,311 domestic positions and 211 snapshots unchanged; expected 60,566 across tables. Migration 047 is additive and stays off main until actual SQL PASS.

255 unique physical IDs and 255 native token/coordinate checks. Two independent complete R8 normalization/profile replays match all three frozen export hashes. 80 checks: 76 pass, four documented CO2 cross-edition mismatches. Twelve offline negative preflight tests pass (real R8 rows, fixture prior snapshot/ID context; actual full prior preflight required on owner checkout). Five Python scripts compile; handoff CRC and member pins verified. No SQL Server execution in reviewer environment. Owner wrapper fetches pinned R3 Release, replays R8, applies 047 twice in the same disposable database as full R7 regression, tests exact readback twice and zero repeat inserts, lineage, 48 technical grouped checksums, five negative mutations and trusted FK/checks. Expected domestic 60,311, new table 255, 211 snapshots, original view 464, Ember 40, MASE 80, MIT 40, R6 51, R7 211 aggregate checks. Publishes candidate scripts, migration, exports, evidence and artifact manifest only after PASS.

## Residual inventory

All 12 previously unused PDF identities / 453 pages (seven Books 2013–18, four press/analysis documents, one financing report) re-profiled. R8 uses existing contributors only. Exact 28 textless pages in two 2013 variants: each p1 cover; p17 buyer sex; p21/22 region/province rankings; p23 private buyer sex/geography; p28 body types; p35 used market; p38 exports by age; p40 turnover; p41 credit; p44 scenario; p45 2014 forecast; p53 organizational business dimensions; p54 methods. 18 observed quantitative panels, six context, two forecast, two organizational; topics reviewed visually, **not numeric extraction**. No duplicate identity inference. December 2024 press/infographic (eac6f7b8 pp4–7) has structured fuel/channel/CO2/fleet data with provider/denominator and estimate differences. 2018 and 2020 press reports include CO2/fuel/policy narrative and other printed counts. Older Book raster European CO2 and market-structure panels, other native tables and 2020–24 raster CO2 maps remain candidates; no OCR or guessed numbers. Historical nine missing monthly powertrain observations, 21 publication hints, 25 unverified dates, 12 unused PDFs and full baseline/integrated replay remain open.

R8 real SQL and independent certification subsequently PASS (see certificate). Next: prioritize exact printed 2024 infographic and older quantitative panels; record remaining sources distinctly rather than silently excluding them.
