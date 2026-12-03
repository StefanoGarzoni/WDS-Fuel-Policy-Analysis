# Category 3 — systematic recovery checkpoint

**Status (2026-12-03):** all ten datasets S09 and P01–P07 closed for selected scopes; category closure pending final integrated audit and B01–B06. [Central discrepancy and outstanding work register](DISCREPANCIES.md) · [Recovery evidence protocol](RECOVERY_PROTOCOL.md). [Category inventory](../README.md) · [Governance](../GOVERNANCE_AUDIT.md) · [Database build/restore](../../database/BUILD_RESTORE.md).

| Order | Dataset | Known recovery targets (not yet claimed recovered) |
| ---: | --- | --- |
| 1 | [EAFO](../charging-infrastructure/README.md) | 25 CSV links with repeated 404; source-native chart endpoints; EU aggregate configurations; HDV and other unresolved exports. |
| 2 | [UNRAE](../italy-registrations/README.md) | 21 legacy hints, nine missing months, 25 unknown contributor dates; all 229 archived PDF identities contribute selected data; 72 residual credit pages at R16 freeze, other Book contents and full baseline replay open. |
| 3 | [Motus-E](../motus-e-charging/README.md) | P07 closed for selected scope; 1,849 facts, territorial/paid/404 limits retained. |
| 4 | [MIMIT charging](../public-charging-costs/README.md) | P07 closed; 40 repeated vintages deferred, October certified, source limits retained. |
| 5 | [Eurostat electricity](../electricity-prices/README.md) | P07 closed; historical annexes and complementary sources certified, non-equivalent definitions retained. |
| 6 | [ACI](../aci-fleet/README.md) | Missing PRA 1970/1972–74/1976–77, unprocessed stock material and historical definitions. |
| 7 | [Eurostat charging](../eurostat-charging/README.md) | Missing national observations and separate regional sources; no invented zero values. |
| 8 | [IEA Trends](../global-ev-trends/README.md) | Older editions beyond 2016/2020, 2026 monthly products and complementary report charts. |
| 9 | [IEA Affordability](../vehicle-affordability/README.md) | Missing 2020, Italy/France after 2022 and Spain; 136 PDF candidate pages, native chart unit/axis interpretation, unknown geography. |
| 10 | [Ember](../ev-registrations/README.md) | Source-specific remaining geographic/time gaps, reported zero/missing/definition differences. |

For each dataset: inspect existing discrepancy/coverage evidence; acquire exact originals or document exhausted official/archive routes; retain original bytes and distinguish new vintages; profile and reconcile; use existing canonical tables wherever compatible; test additions and regressions against old certified scope; publish code, originals, outputs and proof in the dataset folder or indexed Releases; update parent/child docs, ER and source catalog together. No paid/restricted-source bypass and no imputation of missing source observations. Repeat S09 only for newly verified scopes. Closure requires full artifact/replay audit and integrated database build, backup and independently restored instance.

Next: ACI fleet; finish high-value UNRAE gaps and residual EAFO disposition in bounded rounds. [Mandatory post-S09 protocol](../../POST_S09_RECOVERY.md). No category 4 work before completion of the recovery and integration gates.

## Current recovery checkpoint — 2026-11-30

EAFO R3 started: official HDV April 2026 XLSX, AFIR power-class 2020–May 2026 XLSX, Q1 2024 power table, dated news and current chart configuration leads. [Dataset plan](../charging-infrastructure/gap-recovery/README.md). Original S09 unchanged. Owner acquisition needed due reviewer DNS failure. No recovered source data claimed until manifest/byte review.

## Documentation baseline — 2026-11-30

Category 1 precedent reviewed: its recovery overview, central discrepancies, dated search/handoff/extraction reports and all 13 source-specific discrepancy ledgers. [Protocol](RECOVERY_PROTOCOL.md) replicates the evidence and additive certification model. [Central register](DISCREPANCIES.md) maps 32 grouped issues to the ten dataset ledgers, distinguishing acquisition/coverage, analytical limitations and resolved technical/integration issues. Baseline only; EAFO R3 still acquiring. No new data/SQL changes or status promotion.

**EAFO R3 partial review:** [evidence](../charging-infrastructure/gap-recovery/HANDOFF_REVIEW_20261130_R3.md). 32 verified source objects, including three original workbooks, native actual/target power evidence and new discrepancy; R4 continuation and GitHub retention pending. No new certification.

EAFO R4 stopped at 429 after two 404s; 53 remaining jobs, no new object. R3/R4 preservation reviewed and selected extension S06 candidate normalized (5,841 positions, five documents). [Review](../charging-infrastructure/gap-recovery/R4_AND_EXTRACTION_20261130.md). Joint SQL and remaining offline extraction pending.

**EAFO additive S09:** [certificate](../charging-infrastructure/gap-recovery/CERTIFICATION_R3_EXTENSION.md), 5,841 additional observations, 17,424 combined. Real SQL 046 precision/quarterly regression passed; ten annual comparison residuals and nine prior NULL totals with alternative numerical evidence retained. 25 historic URLs / 53 R4 jobs still open; remaining offline extraction next.

EAFO residual review: [audit](../charging-infrastructure/gap-recovery/RESIDUAL_REVIEW_20261130.md). 136 additional selected positions; 87 map references to reconcile against previous archives, new November HDV XLSX lead, 44 PDF pages screened. Joint SQL pending; 25 old CSVs and 53 R4 jobs remain documented. No new requests.

**EAFO current round checkpoint:** [disposition](../charging-infrastructure/gap-recovery/RECOVERY_DISPOSITION_20261130.md) · [residual S09](../charging-infrastructure/gap-recovery/CERTIFICATION_RESIDUAL.md). 5,977 added physical positions, 17,560 combined; 46 migrations unchanged. Map comparison verified (83 new paths vs initial CSV corpus; four shared paths). Outstanding acquisition and extraction issues explicitly carried forward, not closed. Next scheduled recovery: UNRAE. Final category audit, integrated database and backup/restore still mandatory.

**UNRAE R3 started:** [historical research and owner review](../italy-registrations/gap-recovery/HISTORICAL_GAP_RECOVERY_20261130.md). Exact nine months/21 publication hints remain open; two official Pocket candidates do not establish monthly fuel counts. Full page inventory and exact supplementary originals requested from GitHub-only replay. EAFO outstanding limitations carried forward; no change to either S09.

UNRAE R3: [archive and selected extraction review](../italy-registrations/gap-recovery/R3_HANDOFF_AND_EXTRACTION_20261130.md). Two new original Pocket PDFs, 930 selected cells / 11 tables / seven contributors, two deterministic replays. 53 auto-registration revision groups, 17 Pocket share discrepancies. SQL and archive publication pending; original S09 and nine monthly gaps unchanged.

**UNRAE R3 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R3.md). 930 additional cells, 51,685 combined; Release asset digest and candidate artifacts verified; 464 monthly view rows unchanged. Remaining 17 unused PDFs, 43 original textless pages, 24 unknown contributing-PDF dates, nine months and 21 hints. Further supplementary extraction next; no new DDL or category closure.

UNRAE R4 candidate: [regional and CO2 review](../italy-registrations/gap-recovery/R4_REGIONAL_CO2_EXTRACTION_20261130.md). 1,635 new selected positions, no schema change; 124 regional revision groups and one missing CO2/channel cell preserved. Real SQL pending. Further extraction and historical gaps remain open.

**UNRAE R4 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R4.md). 1,635 added, 53,320 combined, 211 contributors. Full regression and fresh owner Release retrieval PASS; 12 unused PDFs, 25 unknown dates, nine months/21 hints and further extraction open. No new DDL.

UNRAE R5 candidate: [province/brand, non-passenger fuel and CO2 review](../italy-registrations/gap-recovery/R5_PROVINCE_VEHICLE_CO2_EXTRACTION_20261130.md), 5,198 added positions, nine existing snapshots, expected 58,518 total. 80 revision groups, 412 blanks/five dashes, protocol/vehicle/population boundaries retained. 28 textless pages screened, 15 originals still needed. At candidate freeze real SQL was pending; no new DDL or closure.

**UNRAE R5 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R5.md). 5,198 added, 58,518 combined, 211 contributors. Independent original replay twice and three export hashes PASS; real SQL full regression PASS. 12 unused PDFs, 25 unknown dates, nine months/21 hints and further extraction open; 15/43 textless pages require baseline bytes, 28 screened by topic only. No new DDL or category closure.

UNRAE R6 candidate: [fuel demand, mileage and historical CO2](../italy-registrations/gap-recovery/R6_FUEL_DEMAND_MILEAGE_CO2_20261130.md), 176 exact positions, expected 58,694 combined, nine reused snapshots, 34 rounding checks PASS, 15 revisions retained. SQL pending; R5 S09 unchanged. Seven baseline originals requested for 15 textless pages, no new gap closure.

**UNRAE R6 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R6.md), 176 added / 58,694 combined, 211 contributors; owner real SQL and independent artifact verification PASS. [Textless review](../italy-registrations/gap-recovery/TEXTLESS_BASE_REVIEW_20261130.md): 15/15 baseline pages classified without data, other 28 topic-screened only. No new historical month, new snapshot, schema migration or category closure.

UNRAE R7 selected candidate: [regional CO2 and emission-band review](../italy-registrations/gap-recovery/R7_REGIONAL_CO2_BANDS_20261130.md). 1,617 positions (one blank), expected 60,311 combined; six reused baseline snapshots. 240 revision groups, 179 rounding checks and 30 count/subtotal checks; 2020 conflicting printed band labels preserved. SQL pending; R6 S09 unchanged. European tables require separate geographic semantics; no new DDL or gap closure.

**UNRAE R7 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R7.md). 1,617 added / 60,311 combined, 211 contributors; independent replays and real SQL PASS, no new DDL. Remaining historical and supplementary gaps open. R3 review archive retrieved again, 31/31 members verified.

UNRAE R8 selected candidate: [European market comparison](../italy-registrations/gap-recovery/R8_EUROPEAN_MARKET_20261130.md). 255 positions, nine reused snapshots, expected 60,566 across two tables; additive 047 companion proposed with exact country/comparator separation, 035/036 unchanged. 28 textless pages re-screened (18 quantitative panels open), 12 unused identities / 453 pages re-inventoried. Real SQL pending, historical gaps unchanged.

**UNRAE R8 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R8.md). 255 comparative positions, 60,566 total / 211 snapshots; canonical 047 applied twice, previous 035/036 regression PASS. 18 quantitative image-only panels, 12 unused PDFs and historical gaps remain open. Next selected recovery: December 2024 infographic and older quantitative panels.

UNRAE R9 selected candidate: [press CO2 and market tables](../italy-registrations/gap-recovery/R9_PRESS_CO2_MARKET_20261130.md). 484 native positions, four newly contributing already archived PDFs, expected 61,050 / 215; 035/036/047 unchanged. 43 cross-vintage count discrepancies flagged, no historical monthly powertrain gap closure. Eight remaining unused PDF identities expected after certification; other unselected content remains open. Real SQL pending.

**UNRAE R9 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R9.md). 484 additional press positions, 61,050 combined / 215 snapshots; no new DDL. Eight unused PDF identities remain; 18 quantitative image-only panels and historical gaps open. Next selected recovery: historic Books.

UNRAE R10 selected candidate: [historical EV/hybrid charts](../italy-registrations/gap-recovery/R10_HISTORICAL_RASTER_EV_HYBRID_20261130.md), 278 printed values, seven archived Book identities, 14 chart regions, expected 61,328 / 222. Manual transcription, 21 differing vintage groups, identical 2013 chart variants and one arithmetic discrepancy retained. No new DDL or historic monthly gap closure. One unused finance PDF expected after certification; other image-only panels and tables remain open. Real SQL pending.

**UNRAE R10 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R10.md). 278 additional historical chart-label positions, 61,328 combined / 222 snapshots; no new DDL. One unused finance PDF, 18 quantitative image-only panels and historical gaps remain open. Next selected recovery: finance report and quantitative panels.

UNRAE R11 selected candidate: [Credit & Mobility press claims](../italy-registrations/gap-recovery/R11_CREDIT_MOBILITY_PRESS_20261201.md). 26 exact native prose positions, one archived identity newly contributing, expected 61,354 / 223; no new DDL or monthly-gap closure. All original 223 PDF identities would contribute; separate linked 41-page report identified but original bytes not acquired. Optional owner retrieval bundled with SQL; 18 quantitative image-only panels and other gaps remain open. Real SQL pending.

**UNRAE R11 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R11.md). 26 native press claims, 61,354 combined / 223 snapshots, no new DDL. All previously acquired PDF identities contribute. Linked 41-page report remains a separate acquisition candidate after optional identity check rejection; 18 quantitative image-only panels, other content and historical gaps open.

**UNRAE R12 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R12.md). 334 printed positions across 18 selected quantitative textless panels, two reused snapshots; 61,688 / 223. Identical-image variants, manual transcription, no new DDL. Other content and historical gaps remain. Full report owner quarantine ready; independent original review pending.

**UNRAE R13 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R13.md). 289 positions, 61,977 / 224. Private archive and SQL PASS. September 2026 verified in quarantine; four earlier articles require URL encoding retry. Remaining chart pages and historical gaps open.

**UNRAE R14 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R14.md). 668 positions, 62,645 / 229. All six credit editions archived and contributing. Eleven February chart pages, other edition content, historical gaps and full replay remain open.

**UNRAE R15 additive S09:** [certificate](../italy-registrations/gap-recovery/CERTIFICATION_R15.md). 985 positions, 63,630 / 229. February chart pages represented by selected values. 116 other edition pages, legacy gaps and full replay remain open.

**UNRAE R16 additive S09:** [credit demographics and monthly series](../italy-registrations/gap-recovery/R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md). 794 positions, 44 pages, 5 reused source identities; 64,424 / 229 verified. 72 residual credit pages at freeze; historical gaps and full replay open. SQL and canonical replay PASS. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R16.md). R17A separate candidate.

**Operating refinement (2026-12-01):** apply P01–P07 to every dataset. Existing residual page inventories are review queues, not mandatory exhaustive extraction targets. Prioritize missing comparable periods/territories and useful measures; record explicit exclusion/defer reasons and combine acquisitions/SQL.

**Motus-E P01–P04:** [review](../motus-e-charging/gap-recovery/POST_S09_REVIEW_20261201.md). 25/25 national quarters, no physical duplicates; 217 repeat groups and 25 differing-value groups. One 23-target batch (20 archived, three new URLs), owner acquisition pending. UNRAE R17A remains separate candidate; high-value gaps and one cumulative SQL gate still open.

**Motus-E P05:** [selected recovery](../motus-e-charging/gap-recovery/POST_S09_CANDIDATE_20261201.md). 192 additional positions (70 regional, 59 provincial, 63 national), 3 new source snapshots. Expected 1,849 / 329; real SQL and archive publication pending. S09 unchanged; final owner gate passed; see certificate below.

**Motus-E P07 closed (selected scope):** [certificate](../motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md). 1,849 facts / 329 snapshots; no further marginal round. Next MIMIT charging costs; UNRAE high-value gaps and EAFO disposition remain open.

**MIMIT P01–P05:** [review](../public-charging-costs/gap-recovery/POST_S09_REVIEW_20261201.md). 4,143 physical positions, no duplicates or internal gaps; 32 complete 23-month series. Bounded fresh acquisition and conditional final SQL pending. Defer 40 additional raster vintages; no new data yet.

**MIMIT October P05:** [selected recovery](../public-charging-costs/gap-recovery/OCTOBER_CANDIDATE_20261201.md). New October report, 45 positions; two exact local replays PASS. Expected 4,188 / 15; single cumulative real SQL and original archive publication pending.

**MIMIT P07 closed:** [certificate](../public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). 4,188 facts / 15 reports; 32 complete 24-month series. 40 repeated vintages deferred; November and historic access limits retained. Next Eurostat electricity prices.

**Eurostat electricity P01–P04:** [review](../electricity-prices/gap-recovery/POST_S09_REVIEW_20261202.md). 239,085 cells / 3,105 series audited; 900/900 focus observations, 40 earlier Italian gaps. One batch of official refresh, legacy and three complementary targets, owner acquisition pending.

**Eurostat electricity P05 checkpoint:** [candidate](../electricity-prices/gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md). 554,883 additional source cells normalized; targeted two historical annexes and cumulative SQL remain.

**Eurostat electricity P05 frozen:** [final candidate](../electricity-prices/gap-recovery/FINAL_CANDIDATE_20261202.md). Historical annex recovery complete; 688,683 additional cells replayed and checked. One cumulative SQL gate and original publication pending.

**Electricity P07 closed:** [certificate](../electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md). 688,683 additions, 927,768 total; all selected acquisitions and SQL complete, early modern gaps retained. Next ACI fleet.

**ACI P01–P04 checkpoint:** [review](../aci-fleet/gap-recovery/POST_S09_REVIEW_20261202.md). Existing stock S09 unchanged. Material turnover/radiazioni selection and Auto-Trend acquisition in one batch; six historic gaps retained. Direct owner audit and source review pending.

**ACI P05 frozen:** [final turnover candidate](../aci-fleet/gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md). One final owner gate includes targeted December 2022 gap, two canonical reader replays, additive SQL and private Release. No further acquisition planned.

**ACI P07 closed:** [certificate](../aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md). 93,031 additional facts; 25 × 322 months, no Auto-Trend gaps. Early PRA and vintage limits retained. Next Eurostat Charging.

**Eurostat Charging P01 complete:** [review](../eurostat-charging/gap-recovery/POST_S09_REVIEW_20261202.md). Nine missing target country-years, preserve original definitions; regional charging and stock sources selected, owner acquisition pending.

**Eurostat Charging P05 candidate:** [regional recovery](../eurostat-charging/gap-recovery/REGIONAL_CANDIDATE_20261202.md). 596,808 native additions / 322,790 numeric, five source cubes; national unchanged; two exact replays and independent original census PASS. One cumulative SQL gate and private publication pending.

**Eurostat Charging P07 closed:** [certificate](../eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md). 596,808 additional cells, 601,078 combined; nine national country-years remain missing. Next IEA Global EV Trends. B01–B06 pending.

**IEA Global EV Trends P01–P04 staged:** [review](../global-ev-trends/gap-recovery/POST_S09_REVIEW_20261202.md). 60,285 frozen physical positions; full census, historical editions, workbook 2025 and latest H1 update candidates in one bounded batch. No new S09 yet.

IEA Trends first acquisition and partial native profile verified: [review](../global-ev-trends/gap-recovery/FIRST_BATCH_REVIEW_20261202.md); final material acquisition and one cumulative SQL gate pending.

IEA Trends P01–P05 selected scope: [cumulative candidate](../global-ev-trends/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). 176 contributing originals, 35,051 native positions; two exact replays; one cumulative real SQL gate and private publication pending.

**IEA Global EV Trends P07 closed:** [certificate](../global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md). 35,051 new positions, 176 snapshots, 065 real SQL PASS with joint 043/045 regression. Next Vehicle Affordability; B01–B06 pending.

**Vehicle Affordability P01–P04 staged:** [review](../vehicle-affordability/gap-recovery/POST_S09_REVIEW_20261202.md). Baseline 48,589 annual positions; TCO/payback, operating costs and corrigenda targeted, no MSRP substitution. Owner acquisition pending.

Vehicle Affordability P01–P05 selected candidate: [review](../vehicle-affordability/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). 20 snapshots, 985 new positions and 624 shared references; no MSRP imputation. One cumulative real SQL gate pending.

**IEA Vehicle Affordability P07 closed:** [certificate](../vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md), 985 additive positions, 20 snapshots, 624 shared 065 references. Joint 043/045/065/066 real SQL PASS. Next Ember; B01–B06 pending.

**Final three combined P01–P04:** [review](FINAL_THREE_REVIEW_20261202.md). Ember/EAFO/UNRAE one acquisition batch, material residual selection and one combined owner SQL invocation. Existing certified scope unchanged.

**Final three P05 candidate:** [cumulative review](FINAL_THREE_CANDIDATE_20261202.md), 48,023 additional structured positions and 10,879 separate native UNRAE tokens. One real SQL gate pending; prior certificates unchanged.

## Current checkpoint — 2026-12-03

[Final three P07 certificate](CERTIFICATION_FINAL_THREE.md). Ember 93,625, EAFO 17,737, UNRAE 65,720 structured positions and 10,879 separate UNRAE native tokens. 10/10 selected P01–P07 dispositions complete. [Category integration readiness](CATEGORY_INTEGRATION_READINESS_20261203.md). All earlier next-step entries are historical; no additional marginal recovery planned unless material evidence emerges.
