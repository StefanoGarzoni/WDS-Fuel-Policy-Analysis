# Gap Recovery — discrepancy and outstanding work register

**Baseline: 2026-11-30.** All ten datasets are S09 for their individually defined frozen scopes. Recovery is in progress; baseline entries below describe the initial checkpoint; dated transitions govern current state. [Category inventory](../README.md) · [Recovery overview](README.md) · [Governance](../GOVERNANCE_AUDIT.md).

This register supplements, rather than replaces, the source-specific discrepancy ledgers. It follows the [Category 1 recovery register](../../fuel-market/gap-recovery/DISCREPANCIES.md) and [completed recovery audit](../../fuel-market/gap-recovery/README.md). Baseline evidence is pinned to [ae6a225](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/ae6a2258e664a972bea1dc095091073059533b8c/01-data-collection/electric-mobility). Counts below describe different grains and may overlap; never sum them into a single count of missing observations.

## Acquisition and coverage gaps

| ID | Evidence / discrepancy | Resolution or next action | State |
| --- | --- | --- | --- |
| C3-GAP-01 | EAFO: 14 HDV CSV URLs returned 404 twice (EAFO-013) | Exact URL census in [manifest](../charging-infrastructure/processed/sql_candidate_manifest.json); inspect fresh declarations and April 2026 official HDV XLSX; distinct vintages until proven comparable | R3 acquisition in progress |
| C3-GAP-02 | EAFO: 11 comparison other-graphs CSV URLs returned 404 twice; extended counterparts acquired | Compare exact source scope, bytes, periods and geography; no replacement based on filename | R3 acquisition in progress |
| C3-GAP-03 | EAFO: EU27 target tracker has no CSV config; 27 national Target kW values have unresolved scale (EAFO-008/016) | Inspect current config and actual Q1 2024 power table; distinguish actual installed power from target; no inferred scale correction | R3 acquisition in progress |
| C3-GAP-04 | EAFO: legacy 33/272, quarterly 44/1,904, annual AC 52/714 and DC 81/952 blank positions; public historical monthly detail and publication dates unverified (EAFO-020/005) | Compare workbook, dated primary publications and separate monthly series; retain blanks and incomplete latest periods; no annual/quarterly disaggregation | Open; R3 leads |
| C3-GAP-05 | UNRAE: 21/35 legacy publication hints not located after 83 attempts; nine numeric powertrain months missing | [Legacy recovery](../italy-registrations/gap-recovery/README.md); exact nine months below; national total counts are not powertrain-specific counts | Partial recovery |
| C3-GAP-06 | UNRAE: All 229 archived PDF identities contribute selected data; 25 contributing PDFs with unknown publication date, 72 residual Credit & Mobility pages at R16 freeze, other Book contents and full baseline replay open (UNRAE-011/012/026) | Classify and extract pertinent tables, preserve overlap, vintage and date uncertainty; distinguish outside-scope finance/context from unprocessed quantitative material | Open |
| C3-GAP-07 | Motus-E: two original URLs 404; 58 omitted linked assets acquired R2 (MOTUS-016) | Revisit 404 only with new primary evidence; identify forecast separately from historical scope | Partial recovery |
| C3-GAP-08 | Motus-E: full 2023 report and purchased XLS restricted; public summary only; additional quantitative tables/figures unmapped | Preserve public originals; authorized alternatives only; inspect remaining territory, motorway and activation measures | Open / restricted subset |
| C3-GAP-09 | MIMIT charging: 36 intermediate raster price charts and four raster p9 cost charts not extracted (MIMIT-04) | Recover native tables if available; otherwise documented image-coordinate estimates with independent reading and uncertainty, never promote to exact printed values | Deferred by materiality (P07) |
| C3-GAP-10 | MIMIT charging: five Aug–Dec 2025 report vintages recovered via Wayback, current-source byte identity unverified; no indexed reports before Aug 2025 or after Sep 2026 in frozen corpus | Check new official links/machine-readable tables and dates; distinguish missing publications from observed Nov 2024–Sep 2026 periods | Partial recovery |
| C3-GAP-11 | Eurostat electricity: historical annexes acquired and diagnostic comparison completed; 2007 method break and original missing cells retained (ELEC-001–003/007–008) | Separate historic and modern definitions, no imputation; see additive certificate | Closed for selected scope; limitations retained |
| C3-GAP-12 | ACI: six PRA years absent (1970, 1972, 1973, 1974, 1976, 1977); ISTAT tax-paid alternatives acquired but different population (ACI-015) | Recover exact PRA series if available, retain ISTAT as separate comparison; no splice | Partial recovery |
| C3-GAP-13 | ACI: earlier detailed fuel distributions incomplete; image-only 2005 note, auxiliary/technical tables and legacy ancillary ANFIA not fully mapped; MIT CNIT PDF TLS failure | Inventory excluded and unprocessed sheets/figures; validate relevant source meanings; official alternate acquisition without TLS bypass | Open |
| C3-GAP-14 | Eurostat charging: 2,603 absent numeric positions, Italy point totals only 2024–25; official national series starts 2019 (EC-02/07/09) | Check national/regional official tables and later vintages; source-defined start and missing positions remain explicit | Open |
| C3-GAP-15 | IEA Trends: API historical 1970–2009 and 2026 and scenarios 2026–34 not returned in targeted probes; 2016/2020 legacy annexes partly extend history | Explore other original editions and separate monthly 2026 products; no inferred unavailable years, no scenarios as observations | Partial recovery |
| C3-GAP-16 | IEA Trends: legacy 3,084 blank positions; report bodies and additional chart material not fully surveyed (IEA-06/09) | Inventory selected additional source tables; keep published vintage, definition and native missingness | Open |
| C3-GAP-17 | IEA Affordability: 2020 missing; Italy/France end 2022, Germany through 2025, Spain absent (AFF-03) | Search complementary official editions; preserve incompatible aggregate series separately, no national backfill by inference | Open |
| C3-GAP-18 | IEA Affordability: 136 keyword-hit candidate pages across four PDFs / 790 pages; PDF-only figures not yet extracted (AFF-05) | Review actual relevant tables/figures and reconcile to 33 certified embedded charts; candidate pages are not missing data counts | Open |
| C3-GAP-19 | Ember: geographic/time coverage provider-specific; Canada/South Africa quarterly, fleet impact latest only, first publication unknown (EV-006/007/009) | Review original methodology and provider release coverage, no invented monthly/historical fleet data | Open |

UNRAE exact unresolved numeric powertrain observation months: 2010-01, 2010-02, 2010-06, 2010-08, 2010-09, 2011-01, 2011-07, 2011-09, 2011-11. Publication hints and missing observations are not the same set.

## Analytical discrepancies and retained limitations

| ID | Evidence / discrepancy | Resolution or next action | State |
| --- | --- | --- | --- |
| C3-GAP-20 | EAFO: 2019 EU27 legacy residual -25,075; AFIR growth text YoY but 1,790/1,790 adjacent-quarter comparisons agree; map/comparison dates conflict (EAFO-014/015/017) | QoQ interpretation validated; preserve aggregate residual and undated comparison values; investigate new dated originals | Mixed: QoQ validated, conflicts open |
| C3-GAP-21 | UNRAE: arithmetic exceptions (222 monthly shares, 20 changes, 31 annual shares), 70 historical revision groups, one source #DIV/0!; Ember YTD differences despite 40 matching monthly counts | Preserve exact tokens, compare vintages and denominators; no administrative explanation inferred | Documented / unresolved comparisons |
| C3-GAP-22 | Motus-E: conflicting headings/dates, six period/metric conflicts, 30 undated positions, regional residuals and activation/power class definitions (MOTUS-001–006/013–022) | Reconcile original dated reports and figures; retain competing counts, separate estimated/unknown power and active vs installed | Documented; further review |
| C3-GAP-23 | ACI: historical territorial boundary changes, one negative stock value, missing 2023 ALTRE national total, 37 matrix residuals and legacy note totals (ACI-009–020/023) | Preserve original flagged values and basis; derived sums separate; no silent repair or decomposition of combined hybrid labels | Documented; further review |
| C3-GAP-24 | Eurostat charging: 129 authentic zeros, 22 fractional NR cells, 128 imputation flags, 2 breaks, 28 total/class residuals; Italy classification discontinuity | Preserve flags, exact decimals and native labels; compare definitions before aggregation | Documented; further review |
| C3-GAP-25 | Eurostat electricity: 102 negative cells, original p/e/d flags, currencies and tax bases, first publication unknown | Retain original values/flags; investigate comparable source evidence without speculative cell-level explanations | Documented limitation |
| C3-GAP-26 | IEA Trends: 15 physical duplicate UAE keys, five out-of-range UAE van shares, 310 unequal cross-vintage comparisons, 6,354 float32-equivalent decimal representations | Physical occurrences retained, canonical dedup and quality exclusion tested; no forced vintage equality | Validated handling; source issues retained |
| C3-GAP-27 | IEA Affordability: 3,425 API-only sample-sales keys, 1,238 blank geographies, all native unit fields blank, mixed chart axes and announcement periods (AFF-02/04/06/07) | Preserve source labels, separate MSRP definition, sample-sales and registrations, future announcements; no invented geography or harmonized chart unit | Documented; semantic review open |
| C3-GAP-28 | Ember: provider-filled zeros, aggregate/modelled estimates and incomplete region membership; Italy October 2026 monthly counts agree with UNRAE but cumulative totals differ (EV-004/005/008) | Preserve original source estimates and revision scopes; compare country definitions and published vintages | Documented; comparison open |
| C3-GAP-29 | First-publication dates and source-specific rights incomplete across datasets; overlapping definitions among charging providers and vehicle count sources | Keep private and preserve terms, dates, source dependencies and exact native definitions; no blanket licensing or independent-measurement claim | Cross-cutting open limitation |

## Resolved technical and reproducibility issues

| ID | Evidence / discrepancy | Resolution | State |
| --- | --- | --- | --- |
| C3-GAP-30 | Archive alignment initially left nine pinned files absent and seven historical ACI packages unpublished | Exact recovery, fresh clone, 58/58 initial entries, 145 historical Git files, seven ACI packages and 11 aliases; [archive review](../archive_retrieval_review.json) | Resolved for frozen archive scope |
| C3-GAP-31 | Shared IEA annual fact could contaminate existing trend views | DDL 045 source-isolation; all four prior views equal before/after additional load; [joint S09](../vehicle-affordability/CERTIFICATION.md) | Resolved (S09) |
| C3-GAP-32 | Full integrated database not yet built; individual real SQL proofs used isolated instances | [Build/restore gates](../../database/BUILD_RESTORE.md); complete unified load, integrity, backup and actual independent restore | Open integration gate |

## Dataset-level detail

All source-specific findings, including resolved parser, acquisition and SQL issues not repeated in the summary above, remain in the original ledgers. Every future finding receives a stable dataset-specific ID; category-level entries group related findings by recovery objective and link to detailed dated evidence.

| Dataset | Complete baseline ledger |
| --- | --- |
| EAFO | [Discrepancies](../charging-infrastructure/DISCREPANCIES.md) · [Recovery](../charging-infrastructure/gap-recovery/README.md) |
| UNRAE | [Discrepancies](../italy-registrations/DISCREPANCIES.md) · [Recovery](../italy-registrations/gap-recovery/README.md) |
| Motus-E | [Discrepancies](../motus-e-charging/DISCREPANCIES.md) · [Recovery](../motus-e-charging/gap-recovery/README.md) |
| MIMIT charging | [Discrepancies](../public-charging-costs/DISCREPANCIES.md) |
| Eurostat electricity | [Discrepancies](../electricity-prices/DISCREPANCIES.md) |
| ACI | [Discrepancies](../aci-fleet/DISCREPANCIES.md) · [Recovery](../aci-fleet/gap-recovery/README.md) |
| Eurostat charging | [Discrepancies](../eurostat-charging/DISCREPANCIES.md) |
| IEA Trends | [Discrepancies](../global-ev-trends/DISCREPANCIES.md) |
| IEA Affordability | [Discrepancies](../vehicle-affordability/DISCREPANCIES.md) |
| Ember | [Discrepancies](../ev-registrations/DISCREPANCIES.md) |

No issue is removed merely because a replacement source or additional observation was acquired. Record exact recovered/remaining counts and status transitions, with evidence, in each dated recovery report. Final category audit must reconcile this register with all source-specific ledgers; these 32 grouped entries are a baseline, not a final exhaustive issue count.

## R3 status transition — 2026-11-30

C3-GAP-01/02: 20 same-path new declared URLs and 22 alternative routes identified; 0 attempted before HTTP 429, no original old URL closed. C3-GAP-03: new dated EU27 inline actual/target chart and Q1 2024 actual-power table acquired; workbook formula disagrees with all 27 target values, unresolved. C3-GAP-04: official workbook historical classes and dated publications acquired, not yet normalized. See [EAFO R3 review](../charging-infrastructure/gap-recovery/HANDOFF_REVIEW_20261130_R3.md) and dataset IDs EAFO-022–025. Partial acquisition only, no additive S09.

R4 transition: C3-GAP-01/02 remain open: two renewed HDV URLs 404, Greece 429, 53 candidates pending; no new source bytes. C3-GAP-03/04: selected native R3 normalization candidate (5,841 positions); precision issue EAFO-027, proposed 046. See [R4 review](../charging-infrastructure/gap-recovery/R4_AND_EXTRACTION_20261130.md). Other acquired charts/news/PDF remain unprocessed.

Selected R3 additive S09: C3-GAP-03/04 partially addressed with 5,841 certified native positions. Ten annual vintage residuals retained, eight old NULL Q4 totals have separate workbook sums and Malta Q1 2024 has 101 points vs prior NULL. EAFO-027 precision issue resolved; EAFO-028/029 documented. 25 old URLs/53 R4 jobs remain open; 27 target formula differences unresolved. [Certificate](../charging-infrastructure/gap-recovery/CERTIFICATION_R3_EXTENSION.md).

Residual transition: C3-GAP-01/02/04/20 — 87 map CSV references require prior-archive matching; new November HDV workbook lead not acquired. 136 selected new reported positions, 27/27 2025 workbook corroboration. Reporter subset, geography, denominator and date conflicts flagged (EAFO-030–033); other country prose and vehicle/price charts inventoried, not exhaustively mapped. [Review](../charging-infrastructure/gap-recovery/RESIDUAL_REVIEW_20261130.md). No extra S09 yet.

Residual S09 transition: C3-GAP-01/02/04/20 — 136 added certified positions, 17,560 combined EAFO. 87 map references, zero exact prior URL matches, four shared paths and 83 new paths vs original CSV corpus; no R4 pending path overlap. Rate-limited acquisition, new HDV workbook, target disagreements, unprocessed country prose and vehicle/price labels remain open or routed for review. [Disposition](../charging-infrastructure/gap-recovery/RECOVERY_DISPOSITION_20261130.md). No false closure.

UNRAE R3 transition: C3-GAP-05/06 — official historical catalogue and early Pocket publications reviewed as leads; no new exact monthly original located. Two targeted public PDF acquisitions and full 221-document offline inventory planned; no inferred publication dates or monthly fuel counts. [Report](../italy-registrations/gap-recovery/HISTORICAL_GAP_RECOVERY_20261130.md), UNRAE-014/015. Existing certificate unchanged.

UNRAE R3 transition: C3-GAP-05/06/21 — two new Pocket originals acquired, no exact monthly gap filled. All 22 supplementary native texts independently match owner profile; 930 selected cells normalized, 17 Pocket share comparison differences and 53 auto-registration revision groups retained. Two absent hydrogen count cells not imputed. Remaining complementary material and 43 textless pages open; see UNRAE-016–018 and [review](../italy-registrations/gap-recovery/R3_HANDOFF_AND_EXTRACTION_20261130.md). No additive S09 yet.

UNRAE additive S09 transition: C3-GAP-05/06/21 — 930 selected positions certified; 51,685 combined. 17 Pocket comparison differences and 53 revision groups retained; two blank cells not imputed. 17 unused PDFs remain, 24 contributing PDFs lack verified dates (22+2). Nine observation months and 21 publication hints unresolved. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R3.md). Further supplementary extraction open.

UNRAE R4 transition C3-GAP-06/21: 1,635 selected native regional and CO2/channel positions; 124 count revision groups retained, one missing count left NULL. Regional all-fuel registration totals not regional EV counts or residence. CO2 bands not powertrains, overlapping subtotal and unavailable WLTP preserved. [Review](../italy-registrations/gap-recovery/R4_REGIONAL_CO2_EXTRACTION_20261130.md), UNRAE-020/021. SQL pending; no closure of C3-GAP-05 or remaining extraction.

UNRAE R4 S09 transition: C3-GAP-06/21 — 1,635 selected regional/CO2 positions certified, combined 53,320. 124 revision groups, one blank, distinct geographical/CO2 scopes retained. 12 unused PDFs, 25 unknown dates, 43 textless pages remain; C3-GAP-05 unresolved. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R4.md). Further extraction open.

UNRAE R5 transition C3-GAP-06/21: 5,198 selected positions normalized; MIT province-owner-residence/brand matrix is not regional EV counts, 404 blanks retained; separate non-passenger vehicle classes and CO2 protocols, 80 revision groups. 28/43 textless pages screened by topic, 15 require original base PDF bytes. [Review](../italy-registrations/gap-recovery/R5_PROVINCE_VEHICLE_CO2_EXTRACTION_20261130.md), UNRAE-023–026. At candidate freeze SQL was pending; C3-GAP-05 and remaining extraction open.

UNRAE R5 S09 transition: C3-GAP-06/21 — 5,198 positions certified, 58,518 combined, no new snapshots or DDL. All 80 revision groups, 412 blanks, five dashes and 120 partial sums retained. 28 textless pages screened by topic only; 15 require base bytes. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R5.md). C3-GAP-05 and further extraction remain open.

UNRAE R6 transition C3-GAP-06/21: 176 selected native fuel-demand, mileage and CO2 positions; 15 revision groups, provider/estimation/measurement-protocol distinctions preserved. [Review](../italy-registrations/gap-recovery/R6_FUEL_DEMAND_MILEAGE_CO2_20261130.md), UNRAE-027. SQL pending; remaining extraction and C3-GAP-05 open.

UNRAE R6 S09 transition C3-GAP-06/21: 176 certified positions, 58,694 total. No new DDL/snapshots. All 15 baseline textless pages classified (14 white, one cover); other 28 topic-screened only. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R6.md) · [page evidence](../italy-registrations/gap-recovery/TEXTLESS_BASE_REVIEW_20261130.md). C3-GAP-05 and further extraction remain open.

UNRAE R7 transition C3-GAP-06/21: 1,617 selected regional CO2 and emission-band positions, 240 regional revision groups; one original blank, 2020 count/share band mismatch and WLTP/unspecified protocol boundaries retained. [Review](../italy-registrations/gap-recovery/R7_REGIONAL_CO2_BANDS_20261130.md), UNRAE-029–031. Real SQL pending, nine missing monthly observations and further extraction open.

UNRAE R7 S09 transition C3-GAP-06/21: 1,617 additional verified cells, 60,311 combined. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R7.md). UNRAE-029/030 selected scope certified; UNRAE-031 and historical gaps remain open. No schema change.

UNRAE R8 transition C3-GAP-06/21: 255 native international positions selected; four CO2 change residuals and four repeated total labels preserved. 12 unused PDFs / 453 pages; 28 textless panels re-screened, 18 observed quantitative panels still open. UNRAE-031/032–034: proposed 047 companion avoids mapping foreign or four-market comparator data as IT. [Review](../italy-registrations/gap-recovery/R8_EUROPEAN_MARKET_20261130.md). Real SQL pending; no S09 increment or historical gap closure yet.

UNRAE R8 S09 transition C3-GAP-06/21: 255 comparative positions certified with canonical 047, 60,566 combined. Selected UNRAE-031/032 geography resolved; UNRAE-033 differences preserved, UNRAE-034 residual and historical gaps open. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R8.md).

UNRAE R9 transition C3-GAP-06/21: 484 selected press cells (2018, 2020, 2024), four newly contributing original identities, 43 cross-vintage residuals, separate 2024 headline/method-UNRAE denominator, overlaid duplicate text layer collapsed. UNRAE-035/036 documented. [Review](../italy-registrations/gap-recovery/R9_PRESS_CO2_MARKET_20261130.md). Real SQL pending; certified counts and historical gaps unchanged.

UNRAE R9 S09 transition C3-GAP-06/21: 484 additional positions, 61,050 combined / 215 contributors. Four archived press identities now contribute. UNRAE-035/036 selected scopes certified with 43 documented differences; eight unused PDF identities, 18 quantitative image-only panels and historical gaps remain open. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R9.md).

UNRAE R10 transition C3-GAP-06/21: 278 selected visually transcribed historic EV/hybrid chart labels, seven newly contributing PDF identities, 21 difference groups; 38 identical-chart-variant positions flagged, one same-chart growth discrepancy, ten absent/clipped values omitted. UNRAE-037 records chart-region rather than native token bbox. [Review](../italy-registrations/gap-recovery/R10_HISTORICAL_RASTER_EV_HYBRID_20261130.md). Real SQL pending; certified counts and monthly gaps unchanged.

UNRAE R10 S09 transition C3-GAP-06/21: 278 additional printed chart-label positions, 61,328 combined / 222 contributors. Seven archived Books now contribute. UNRAE-037 selected scope certified for source identity, frozen transcription and SQL; no independent pixel rereading claimed. One unused finance PDF, 18 quantitative image-only panels and historical gaps remain open. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R10.md).

UNRAE R11 transition C3-GAP-06/21: 26 selected native credit/market press claims, one newly contributing archived PDF; UNRAE-038 explicitly distinguishes requests vs grants/registrations/transfers, pp vs %, exact vs rounded and uncertain denominators. Expected 61,354 / 223, no new DDL. Linked full report is a separate raw acquisition candidate; actual bytes pending. [Review](../italy-registrations/gap-recovery/R11_CREDIT_MOBILITY_PRESS_20261201.md). Real SQL pending; certified counts and monthly gaps unchanged.

UNRAE R11 S09 transition C3-GAP-06/21: 26 native press claims certified, 61,354 / 223. UNRAE-038 selected scope resolved, not exhaustive content coverage. Full report optional acquisition failed identity/page census on both official hosts. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R11.md). Historical and quantitative gaps remain open.

UNRAE R12 transition C3-GAP-06/21: all 18 previously inventoried quantitative textless panels selected, 334 positions; UNRAE-039 preserves source variants, partial geographic ranks, provisional/partial-year scopes, body method and Assofin funded flows vs Experian requests. [Review](../italy-registrations/gap-recovery/R12_HISTORICAL_TEXTLESS_PANELS_20261201.md). SQL pending, certified counts and historical gaps unchanged. Full report still unacquired; quarantine retry does not establish source identity.

UNRAE R12 S09 transition C3-GAP-06/21: 18 previously inventoried quantitative textless pages now represented by 334 printed positions; 61,688 / 223. UNRAE-039 selected scope resolved, not full-content coverage. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R12.md). Credit report downloaded to owner quarantine (41 pages, title-text check false); original candidate not yet independently verified. Historical and other quantitative gaps open.

UNRAE R13 transition C3-GAP-06/21: original full report independently verified; 289 selected chart-label positions, 16 selected chart pages. UNRAE-040 documents chart/prose differences, used-series legend conflict, identical pp labels and one obscured value. [Review](../italy-registrations/gap-recovery/R13_CREDIT_MOBILITY_FULL_20261201.md). SQL and raw archive publication pending; 16 remaining chart pages and five other report editions open. Certified counts unchanged.

R13 S09 C3-GAP-06/21: UNRAE-040 selected scope certified. UNRAE-041 one verified quarantine original, four earlier editions not retrieved because of URL encoding. [Review](../italy-registrations/gap-recovery/recovery_20261130/r13/other_editions_review.json). Historical gaps open.

UNRAE R14 C3-GAP-06/21: UNRAE-041 retrieval retry completed, five additional original reports verified. UNRAE-042 preserves 17 differing same-window groups, year-only/provisional flags and three obscured omissions. [Review](../italy-registrations/gap-recovery/R14_CREDIT_VINTAGES_REGIONAL_20261201.md). No certified count change until SQL and archive gates.

R14 S09 C3-GAP-06/21: UNRAE-041 known five additional original reports archived and contributing; UNRAE-042 selected scope certified, 17 revision groups and omissions preserved. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R14.md). No claim of complete contents or historic coverage.

UNRAE R15 C3-GAP-06/21: UNRAE-043 selected 985 printed labels, 144 explicit omissions, 124 same-report repeat flags, age/used legend and denominator ambiguity retained. [Review](../italy-registrations/gap-recovery/R15_CREDIT_RESIDUAL_NATIVE_20261201.md). No certified count change until SQL; other content and legacy gaps open.

R15 S09 C3-GAP-06/21: UNRAE-043 selected scope certified; 144 omissions, 124 repeat-label flags and period/denominator limitations retained. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R15.md). Remaining content and legacy gaps open.

UNRAE R16 C3-GAP-06/21: UNRAE-044 selected 794 labels, original 97.3% price-share sum retained, 11 differing vintage groups, 24 repeat flags and 138 monthly grid omissions. [Review](../italy-registrations/gap-recovery/R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md). No certified count change until SQL.

R16 S09 C3-GAP-06/21: UNRAE-044 selected scope certified; 794 positions, source discrepancy and omission/revision flags preserved. [Certificate](../italy-registrations/gap-recovery/CERTIFICATION_R16.md). Further content and legacy gaps open.

Motus-E P01–P04: MOTUS-026/027 — direct territorial coverage gaps; 217 core count repeat groups, 25 differing-value groups, zero physical duplicates. [Review](../motus-e-charging/gap-recovery/POST_S09_REVIEW_20261201.md). Preserve vintages and review consolidated source package before normalization; no new S09 increment.

Motus-E P05: MOTUS-028 — 23/23 source objects verified, 192 selected additional positions. Partial ranks, inconsistent dates and scope boundaries explicitly retained or excluded. [Review](../motus-e-charging/gap-recovery/POST_S09_CANDIDATE_20261201.md). No S09 increment before real SQL.

Motus-E MOTUS-026–028: post-S09 selected recovery closed; 192 additions certified, 217 repeat and 25 differing-value groups remain source-labelled, partial territory and paid/404 limits retained. [Certificate](../motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md).

MIMIT post-S09: [coverage audit and bounded gate](../public-charging-costs/gap-recovery/POST_S09_REVIEW_20261201.md). No internal time holes; 40 repeated-vintage raster charts explicitly deferred, exact vs estimated values and source-access limits retained. Live refresh and final SQL pending.

MIMIT post-S09: October 2026 original verified, 45 new selected positions; five old 404s and two November 404s remain explicit. [Candidate](../public-charging-costs/gap-recovery/OCTOBER_CANDIDATE_20261201.md). No arbitrary source correction or new S09 yet.

MIMIT C3-GAP-09/10 disposition: selected post-S09 closed; October original added and certified, five old URLs and both November probes 404; 40 repeated raster vintages deferred with rationale. [Certificate](../public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). Revisit only material new evidence.

Eurostat electricity ELEC-007/008: 40 early Italian modern-band gaps; no study-period gaps across 60 EUR target series. [Review](../electricity-prices/gap-recovery/POST_S09_REVIEW_20261202.md); legacy annex reconciliation and complementary price/component acquisition pending.

Eurostat electricity ELEC-007/008: three complementary sources acquired and normalized, household refresh identical. Two historical annexes missed by collector filter, targeted recovery pending. [Candidate evidence](../electricity-prices/gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md).

Eurostat electricity ELEC-007/008: two historical annexes recovered, modern gaps not imputed; legacy duplicates/vintages retained separately and diagnostic comparisons documented. [Final candidate](../electricity-prices/gap-recovery/FINAL_CANDIDATE_20261202.md). No further marginal acquisition intended.

Eurostat ELEC-007/008 closed for selected scope; annexes preserved, overlap diagnostic 29,907 equal, no differing matched values. Early Italian modern-band gaps remain source limitations, no imputation. [Certificate](../electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md).

ACI C3-GAP-12/13/23: preserve early tax-paid/PRA distinction and documented anomalies. Bounded historical search yielded no verified equivalent gap-filling source; defer redundant notes/ancillary harmonization. [Targeted turnover acquisition](../aci-fleet/gap-recovery/POST_S09_REVIEW_20261202.md) pending; no closure yet.

ACI C3-GAP-12/13/23: owner stock audit and 49 turnover originals reviewed; local printed province/month total residuals retained/flagged, ambiguous Annuario 2026 cohort labels not typed. Six PRA gaps retained; December 2022 Auto-Trend supplemental PDF targeted in final gate. [Candidate](../aci-fleet/gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md).

ACI C3-GAP-12/13/23 selected disposition: certified turnover addition; December 2022 recovered, six PRA years unresolved, 254 flagged totals and 366 differing Auto-Trend vintage groups preserved. [Certificate](../aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md).

Eurostat Charging EC-07/09: national 19/28 focus totals, source limits retained. [Post-S09 review](../eurostat-charging/gap-recovery/POST_S09_REVIEW_20261202.md) targets official refresh and separate regional scope; GISCO fine-grid deferred with rationale.

Eurostat Charging EC-07/09: national refresh unchanged; five regional cubes recovered, travel-time 404 and non-focus scope deferred. Native geography/flagged gaps preserved; no national backfill. [Candidate](../eurostat-charging/gap-recovery/REGIONAL_CANDIDATE_20261202.md).

Eurostat Charging EC-07/09 selected disposition: S09 additive regional scope certified; nine national gaps and EV stock 2011 retained; travel-time deferred. [Certificate](../eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md).

IEA Trends IEA-01/06/09: [review](../global-ev-trends/gap-recovery/POST_S09_REVIEW_20261202.md). Source-limited legacy years, separate annual vintage and 2026 subannual evidence targeted; no fabricated years or overwritten vintages.

IEA Trends: 2025/26 native key revisions, legacy scope, source-native chart signs/ranges, estimated vs historical and periodic measures preserved; no forced harmonization. [Cumulative candidate](../global-ev-trends/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md).

IEA Trends selected recovery closed: preserve annual source vintages, native chart axes/signs and model/periodic labels. Annual 2026 empty, no full monthly feed, selected PDF extraction. [Certificate](../global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md).

Vehicle Affordability: [cumulative candidate](../vehicle-affordability/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). TCO duplicate Slovakia/missing Estonia preserved, original/corrected energy-cost values retained, price coverage gaps not inferred.

Vehicle Affordability selected recovery closed: retain MSRP gaps, TCO modelled scope, duplicate country labels and original/corrected figure values. [Certificate](../vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md).

Final three selected recovery disposition closed 2026-12-03: Ember Brazil scope change, removed keys and both vintages retained; EAFO distinct HDV workbook and French AC bytes (no numeric differences), 11 404 and 38 deferred, 87 map references; UNRAE November acquired, 4 flagged share discrepancies, nine missing historical months, 21 hints, unknown dates, 72 screened credit pages and separate native tokens. [Certificate](CERTIFICATION_FINAL_THREE.md). Limits remain; no further marginal round. B01–B06 pending.
