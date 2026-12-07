# ev-incentives gap recovery (2026-12-01/02)

[ev-incentives](../README.md) · [S09 v1 certificate](../CERTIFICATION.md) · [additive certificate](CERTIFICATION_GAP_RECOVERY.md) · [discrepancies](../DISCREPANCIES.md#gap-recovery-updates-2026-12-02)

Additive workspace for one bounded step: (a) history before December 2018, (b) a systematic search for missed 2019-2022 amendments, (c) the open date issues. **Nothing certified in `ev-incentives-S09-v1` was changed**: the 19 fingerprinted files are re-hashed by [test_gap_recovery.py](test_gap_recovery.py), the 23 original tests still pass, and the original loader and validators run unchanged. This directory is not a dataset of its own. Its SQL rows use the companion source ID `POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY` because the certified loader and S08 script assert exact row counts for `POLICIES_AND_INCENTIVES__EV_INCENTIVES`.

## Acquisition (S03)

One batch on 2026-12-01 (UTC), 43 files, 0 failed, 159,906,996 bytes in total: [manifest 1](../raw/SNAPSHOT_MANIFEST_20261201T230017Z.csv) (16 Gazzetta Ufficiale issues and pages, `raw/20261201T230017Z/`) and [manifest 2](../raw/SNAPSHOT_MANIFEST_20261201T230922Z.csv) (Normattiva act page and 26 article versions, `raw/20261201T230922Z/`). Script: [acquire_gap_recovery.py](acquire_gap_recovery.py); every PDF must have the announced length and be readable by `pdftotext`. Two earlier Normattiva attempts of this step (the first stored 26 server error pages as `ok`, the second failed all 26 requests on a script error) were deleted before any use, with their manifests; the script now rejects error pages. No certified or previously cited snapshot was touched.

Reuse: the Gazette terms are **not verified** (as in the S02 assessment); the files are archived as research evidence. Normattiva texts are non-authentic and support in-force dates only.

## (a) History before December 2018

| Scheme | Acts | Disposition |
| --- | --- | --- |
| 2013-2015 low-emission vehicle incentive (DL 83/2012 arts 17-bis to 17-terdecies; electric, hybrid, LPG, methane, hydrogen up to 120 g/km, 20% to EUR 5,000 for 2013-2014 and 15% to EUR 3,500 for 2015 in the best band) | L 134/2012; L 228/2012 c. 422 and 559; DM 11 January 2013; L 164/2014 art. 39 | **Acquired and normalized**: 4 events, 18 grant terms (three dated wordings of six bands), 9 funding lines ([processed](processed/)). The DM is kept as an event only: its terms repeat the law. |
| Same scheme, 2015 allocation removed from art. 17-undecies at 1 January 2015 | L 190/2014 | **Acquired, not applied** (EVI-018): the Gazette note of c. 222 and Normattiva version 4 show the change, the operative sentence was not located. |
| 2007-2010 scrappage and ecoincentive schemes | L 244/2007, DL 5/2009, L 33/2009, DL 40/2010, L 73/2010 | **Acquired, not transcribed** (EVI-021). The schemes are keyed on CO2 or Euro class, not on electric vehicles; a keyword scan of the four readable issues found no electric-vehicle purchase grant. The text layer of the L 244/2007 issue is almost empty (57,000 characters for a 20 MB issue), so it needs OCR. |
| Anything before 2007 (for example 1990s electric-vehicle measures) and 2016-2018 | not searched | **Open** (EVI-021): no source was assessed; this is not evidence that no measure existed. |

Official Gazette data are the only source used. The 2013 decree text (DM 11 January 2013, GU n. 36 of 12 February 2013) states no entry-into-force date: the sentence says it is published in the Gazette and on the ministry site, so `effective_date` stays empty; the 14 March 2013 start seen in trade press was not used.

## (b) Search for missed 2019-2022 amendments

| Method | Result |
| --- | --- |
| Text scan of the 12 acquired Gazette issues 2018-2022 that carry vehicle-grant provisions (list in `build_gap_recovery.CORPUS`) for purchase grants for vehicles ([scan](processed/gr_amendment_scan.csv), 22 passages) | Every passage belongs to an act already in the [inventory](../AMENDMENTS_INVENTORY.md): 0 new provisions. The scan is limited to the issues already acquired. |
| Official list of acts ([Ecobonus portal](https://ecobonus.mimit.gov.it/normativa), read 2026-12-02) | DM 17 October 2023 is the only act described as amending DM 20 March 2019; no act amending DPCM 6 April 2022 other than DPCM 4 August 2022; no 2019-2021 acts listed (first page only). |
| Normattiva versions of DL 83/2012 arts 17-bis to 17-terdecies (26 versions) | Three wordings of art. 17-decies (1 Jan 2013, 12 Nov 2014) and four of 17-undecies match the acts found. |

**Not done:** a scan of acts after 2022 (budget laws 2023-2026, M1 grants from 2025: EVI-010), and of acts that are not Gazette-published ministerial decrees. The EVI-005 conclusion stays: completeness is not claimed.

## (c) Date issues

[Resolutions](processed/gr_date_resolutions.csv) and [exact-key corrections](corrections.json) (19 entries, all additive; the v1 processed files keep their values and [corrections.json](../corrections.json) stays empty):

| Issue | Outcome | Evidence |
| --- | --- | --- |
| EVI-003 DPCM 10 June 2026 | **Resolved**. The Gazette of 7 July 2026 (GU n. 155, notice 26A03342) carries only a notice of the decree of "10 giugno 2026"; art. 9(2) of the DPCM publishes the text on the ministry site. Entry into force on 26 June 2026 (stated by the later directorial decree, with the Corte dei conti registration of 25 June) therefore does not precede a gazette publication of the text. `enacted_date` = 2026-06-10. | GU 155; DPCM art. 9(2) (`raw/20261201T145812Z/025`); DD 27 July 2026 (`039`) |
| EVI-017 DD 23 September 2024 | **Resolved**. Its notice is in GU n. 230 of 1 October 2024 (24A05100). `enacted_date` 2024-09-23; first proven public date 2024-10-01 (basis `GAZETTE_NOTICE`). The 24 September list date remains unproven: use 2024-10-01 for leakage-safe joins. | GU 230 |
| Empty `enacted_date` | **15 acts** (laws, decree-laws, DM, DPCM, directorial decrees) print their own date in the heading: `enacted_date` = document date, checked in each evidence text. Circulars have no enactment. `announced_date` stays empty: no act states one. | per row |
| EVI-013, EVI-014, EVI-015 | **Still open**. The Gazette texts of L 8/2020 (art. 12 c. 2-bis), DL 104/2020 (art. 74) and L 106/2021 (art. 73-quinquies) contain no transitional or retroactive clause, and no official statement of the applicable table for 1-14 August 2020 or of the grant for 1-24 July 2021 was found in a bounded search (official lists, press). | texts re-read |
| c. 77 (L 178/2020) authorisation | **Still open**. L 156/2021 inserts c. 79-bis (efficacy subject to Commission authorisation, art. 108(3) TFEU); no Commission decision or ministry statement was found. | `m027` |

## (d) Source assessment for 1970-2006 and 2016-2018 (S02, 2026-12-03)

Read-only, bounded search (EVI-021, EVI-022); nothing was downloaded into `raw/` and no processed file changed. Every page was read on 2026-12-03.

| Source | Period / issue | Finding | Decision |
| --- | --- | --- | --- |
| [Gazzetta Ufficiale home](https://www.gazzettaufficiale.it/home) | Reuse terms | Body text: reproduction of the electronic texts allowed if the source is cited; only the printed edition is definitive. | **Include** as the reuse statement for Gazette files |
| DM Ambiente 27 marzo 1998, GU n. 179 of 3 August 1998 ([secondary copy, University of Pavia](https://web.unipv.it/mobilita/950003947decreto_27_marzo)) | 1998 | Art. 6: 9 billion lire for citizens' purchases of electric two-wheelers; 5 billion lire for the extra cost of electric, natural-gas or LPG fleet vehicles. The secondary copy is not a source of values. | **Include**, pending an approved S03 download of the Gazette issue |
| Other measures 1970-2006 (for example the 1997-1998 scrappage scheme of DL 669/1996 and DL 324/1997) | 1970-2006 | Seen only in web search results; scrappage schemes are not keyed on electric vehicles, and no source was read | **Defer**: assess with the Gazette issues in the next step |
| L 232/2016 and L 205/2017 (budget laws 2017 and 2018) on [Normattiva](https://www.normattiva.it/) | 2016-2018 | Not read; web search returned no national EV purchase grant | **Defer**: read the texts before recording any absence |
| [Alternative Fuels Observatory, Italy](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/incentives-legislations) | 2016-2018 | Timeline starts with the 2019 Ecobonus; no earlier national purchase grant listed | **Exclude** as a value source; context only |
| Regional schemes (for example Trento, Emilia-Romagna) | 2016-2019 | Seen in search results | **Exclude**: this dataset covers national measures only (README S01) |
| [Commission competition case search](https://competition-cases.ec.europa.eu/search) | EVI-022 | Official State aid register; the page did not render for the automated reader | **Include** as the source of record; search not yet run |
| [Registro Nazionale Aiuti](https://www.incentivitalia.gov.it/rna) | EVI-022 | MIMIT register; transparency section public without login | **Include** as the cross-check; search not yet run |
| [MIMIT Ecobonus updates](https://www.mimit.gov.it/it/ecobonus-aggiornamenti) | 1970-2006, 2016-2018 | Its list starts in April 2022 (S02 of 2026-12-01) | **Exclude** for these periods |

## Files

| File | Contents |
| --- | --- |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) · [build_gap_recovery.py](build_gap_recovery.py) · [test_gap_recovery.py](test_gap_recovery.py) | Acquisition, deterministic build, 16 tests ([QA](processed/S05_GAP_RECOVERY_QA_REPORT.json)) |
| [processed/gr_events.csv](processed/gr_events.csv) · [gr_grant_terms.csv](processed/gr_grant_terms.csv) · [gr_funding.csv](processed/gr_funding.csv) · [gr_program.csv](processed/gr_program.csv) | 4 events, 18 terms, 9 funding lines, 1 program |
| [processed/gr_date_resolutions.csv](processed/gr_date_resolutions.csv) · [corrections.json](corrections.json) · [gr_recertified_rows.csv](processed/gr_recertified_rows.csv) · [gr_amendment_scan.csv](processed/gr_amendment_scan.csv) | Date outcomes, rows added to the certified set, scan result |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) · [validate_gap_recovery.sql](validate_gap_recovery.sql) · [validate_ev_incentives_s08_source_filtered.sql](validate_ev_incentives_s08_source_filtered.sql) · [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) · [run log](processed/S07_S08_GAP_RECOVERY_SQL_RUN.log) | SQL gate in a disposable SQL Server 2025 container |

## SQL mapping and how to read the 2013-2015 rows

Same tables as the certified rows (`wds.incentive_programs`, `wds.policy_events`, `wds.incentive_grant_terms`, `wds.incentive_funding`, view `wds.v_incentive_terms`, function `wds.incentive_terms_known_at`), no new DDL. `percent_value` is the percentage of the purchase price, `cap_eur` the maximum, `vehicle_condition` the CO2 band; the grant is split equally between a state contribution and a seller discount (art. 17-decies c. 2a). **Filter by `applies_from` and `applies_to`.** Wording 1 (L 134/2012) is replaced on 1 January 2013 and never applies; wording 2 (L 228/2012) has no stated start date (30 days after a decree that states none), so `applies_from` is its Gazette date; wording 3 (L 164/2014) applies from 12 November 2014. Values of wordings 2 and 3 are by reference to L 134/2012 where the amending act does not restate them. `funding_kind` values are not additive.

**Interaction with S09 v1 (EVI-020, closed):** `wds.incentive_terms_known_at` and `wds.v_incentive_terms` are not filtered by source, so the unmodified v1 check `known_before_first_publication` (0 rows visible on 2018-12-30) would return 18 once the additive set is loaded. Which validator applies to which database state:

| Database state | Validator | Result |
| --- | --- | --- |
| v1 only (before the additive load) | unmodified `../validate_ev_incentives_s08.sql` and the v1 cross join | all pass |
| v1 + additive rows | [validate_ev_incentives_s08_source_filtered.sql](validate_ev_incentives_s08_source_filtered.sql) (copy of the v1 file; only that check adds `WHERE source_id=@s`; a test proves it is the sole difference), [validate_gap_recovery.sql](validate_gap_recovery.sql), v1 loader rerun and v1 cross join | all pass |

The unmodified v1 S08 script is **not** valid on the combined database and is not run there; the runner script does exactly this split.
