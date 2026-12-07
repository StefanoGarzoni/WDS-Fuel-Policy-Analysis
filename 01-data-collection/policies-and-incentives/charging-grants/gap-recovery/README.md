# charging-grants post-S09 recovery (P01-P07, 2026-12-03)

[charging-grants](../README.md) · [S09 v2 certificate](../CERTIFICATION.md) · [discrepancies](../DISCREPANCIES.md) · [protocol](../../../POST_S09_RECOVERY.md)

Additive workspace for the post-S09 gates. **Nothing certified in S09 v2 is changed**: the six processed CSVs, the loader and `raw/` keep their bytes. This directory is not a dataset of its own.

## P01 — baseline (completed)

[P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) (first freeze, unchanged) and [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json) (completed: semantic repeats, zeros, conflicting vintages, independent arithmetic, ledger status, a quantified gap for every open issue), both from [build_p01_baseline.py](build_p01_baseline.py) at HEAD `47b0372`. Findings are summarized in [DISCREPANCIES.md](../DISCREPANCIES.md).

## P02 — bounded search of the exact gaps (2026-12-03)

Web searches and page reads on 2026-12-03; nothing was downloaded into `raw/` in P02. Every finding below is from an official source unless marked secondary; a secondary source is never used for a value.

| Gap | Searched (official paths first) | Finding | Disposition |
| --- | --- | --- | --- |
| CG-019, 1970-2012 | Gazzetta Ufficiale; Ministero dell'ambiente decrees on urban sustainable mobility (DM 27 marzo 1998, DM 22 dicembre 2000, DM 20 dicembre 2000); ARERA; parliamentary bills 2010-2011 (Camera, Senato); 4 web searches | **DM Ambiente 22 dicembre 2000** "Finanziamento ai comuni per la realizzazione di politiche radicali ed interventi integrati per la mobilità sostenibile nelle aree urbane", GU SG n. 80 of 5 April 2001: art. 4(4) admits "fino al 30% del costo ... le spese di acquisto e di allacciamento alla rete ... di colonnine per la ricarica di veicoli elettrici", if connected to the purchase of co-financed vehicles; beneficiaries are the municipalities of the "Domeniche ecologiche" initiative (art. 5); applications within 90 days of GU publication (art. 6(5)); resources 68,000 million lire for 2000 (art. 3). Text read in the official GU PDF (text layer extracted with `pdftotext -raw`). DM 27 marzo 1998 (ISPRA copy, secondary): art. 6 funds vehicles and services, no charging grant. DM 20 dicembre 2000 (car sharing, same GU issue): no charging provision. ARERA ARG/elt 242/10: tariff incentives for public-charging pilot projects from 2011, a regulator's incentive paid through network tariffs, not a grant act. Bills 2010-2011: not law | **Acquire** GU 80/2001 and normalize the art. 4(4) term (P04-P05); the certificate's "no national charging grant before DL 83/2012" is **wrong** and is corrected by the additive certificate. ARERA: **defer to the owner** (scope decision, P03). 1970-1997: no measure found in this bounded search; the period stays an unverified negative, not a proven absence |
| CG-004, MASE call windows | MASE Investment 4.3 page; MASE FAQ; GU; 2 web searches | The MASE page **already in raw** (`raw/20261202T142548Z/002_8a9aaa2240b2.html`, SHA `ab560376…`) states "(pubblicato il 28 giugno 2024)" for calls 105 and 106 and "(pubblicato il 14 ottobre 2024)" for calls 142 and 143. Nothing states the 2023 publication day of calls 332/333 (a FAQ file name with a date is not evidence) | **Resolve** the site publication date of 4 of 6 calls from existing raw (P05); window timestamps stay rule text (computing them needs a day-count convention the calls do not state); 332/333 stay open |
| CG-005, MIMIT 2024 windows | MIMIT measure pages, press releases, FAQ; 3 web searches | MIMIT press release of 18 April 2025: window "dalle 12.00 del 29 aprile" to "alle 12.00 del 27 maggio 2025" for installations of 2024 (W004). Press release "dall'8 luglio" (first 2024 window, W016). The notice of 4 November 2024 closing W016 on 22 November was found only in secondary press, not on the MIMIT site | **Acquire** both press releases; W016 closing stays open |
| CG-008, public-known dates | MIMIT press releases; GU issues of the MASE ministerial decrees | MIMIT press releases dated 7 Nov 2023 (W002 window 9-23 Nov), 14 Feb 2024 (W003 window 15 Feb-14 Mar), 15 Sep 2026 (W005 opening 22 Sep, decree of the DPCM programme); GU SG n. 36 of 13 Feb 2023 and n. 101 of 2 May 2024 reported (secondary) to carry the MASE DMs of 12 January 2023 and 18 March 2024 | **Acquire** the press releases and the two GU issues; a public-known date is set only where the acquired text names the act or its exact window |
| CG-014, DM/DD 503/2015 | MIT PNIRE page (no act listed); GU; 2 web searches | Text not online. Lazio DGR 258/2016 (regional act) cites "d.d. n. 503 del 22 dicembre 2015"; the type stays contradictory | **Exclude**: inaccessible; stays open |
| CG-015, DPCM 18 aprile 2016 | GU | GU SG n. 151 of 30 June 2016 (official PDF) carries the DPCM | **Acquire**; the event gets act-text evidence |
| CG-016, PNIRE regional table | existing raw `raw/20261202T151359Z/011_492fee897afc.pdf` | `pdftotext -raw` reads Allegato 1 in order: 19 regions/autonomous provinces, 3 amounts each (57 cells) | **Normalize** in P05; no acquisition needed |
| CG-020, effective dates | primary acts in raw | DL 104/2020 art. 115: in force "il giorno successivo a quello della sua pubblicazione" (GU 14 Aug 2020, proven); DM 109 and 110/2024 art. 16: in force the day after GU publication (GU date not in raw) | **Resolve** DL 104/2020 (2020-08-15); DM 109/110 after the GU issue is acquired |
| CG-017, CG-018 | repository | — | Handled at P07 (publication and byte form) |

## P03 — complementary review

| Candidate | Relevance to RQ1-RQ4 | Decision |
| --- | --- | --- |
| PNIRE regional programme amounts (CG-016) | Regional grant intensity 2018 (RQ2/RQ3), regional join key | **Include** (existing raw) |
| DM Ambiente 22 dicembre 2000 (CG-019) | Earliest national charging grant found (RQ1/RQ2) | **Include**: event, program, art. 4(4) term. Funding in lire (68,000 million, area c 28,000 million) is **not normalized**: `wds.incentive_funding` stores EUR only and the charging share of each area is not stated |
| ARERA ARG/elt 242/10 pilot tariff incentives (2011-) | National incentive for public charging, but tariff-financed and regulator-set | **Defer: owner decision** whether S01 "grants" covers regulatory tariff incentives |
| Concession and ranking beneficiary lists (CG-011) | Beneficiary grain, personal data | **Exclude** (unchanged decision) |
| Application counts in MIMIT press releases | Utilization, not grant terms | **Exclude**: belongs to utilization data (`wds.incentive_utilization`) |
| Regional/municipal charger grants | — | **Exclude** (S01) |
| MASE consultation page, GSE operating guide | Context, no new values | **Exclude** |

## P04 — acquisition (2026-12-03)

One batch with `../acquire_charging_grants.py`: snapshot `raw/20261203T155143Z/` (9 files, 0 failed), manifest [SNAPSHOT_MANIFEST_20261203T155143Z.csv](../raw/SNAPSHOT_MANIFEST_20261203T155143Z.csv) (SHA-256 `4cebb68e…`, every file re-hashed equal). Refs used below: `E000` GU SG 80/2001 (DM Ambiente 22 dicembre 2000), `E001` GU SG 151/2016 (DPCM 18 aprile 2016), `E002` GU SG 36/2023 (DM 10 and 11 of 12 gennaio 2023), `E003` GU SG 101/2024 (DM 109 and 110 of 18 marzo 2024), `E004`-`E008` MIMIT press releases of 7 Nov 2023, 14 Feb 2024, 2 Jul 2024, 18 Apr 2025 and 15 Sep 2026. Official Gazzetta Ufficiale PDFs and MIMIT pages; no access restriction was bypassed.

## P05 — additive normalization (2026-12-03)

`python gap-recovery/build_gap_recovery.py` (from the dataset folder) writes, deterministically and without network or SQL:

| Output | Content |
| --- | --- |
| [processed/gr_programs.csv](processed/gr_programs.csv) · [gr_events.csv](processed/gr_events.csv) · [gr_terms.csv](processed/gr_terms.csv) · [gr_windows.csv](processed/gr_windows.csv) · [gr_funding.csv](processed/gr_funding.csv) · [gr_snapshots.csv](processed/gr_snapshots.csv) | Companion source `POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY` (slug `charging-grants-gap-recovery`): 1 program and 1 event for DM Ambiente 22 dicembre 2000 (CG-019), 1 term (art. 4(4), up to 30% of charging-column purchase and connection), 1 rule-only window (90 days from GU publication); 1 event and 57 funding rows for the DPCM 1 febbraio 2018 regional table (CG-016); 2 snapshots |
| [processed/gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | 16 NULL fills and 2 confirmations on v2 rows, each with issue ID, evidence SHA-256 and the exact quote |
| [corrections.json](corrections.json) | 39 exact-key entries (source, snapshot SHA-256, key, field, original NULL/value, new value, issue, evidence) |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | Additive loader, generated with the v1 `loader_sql` pattern (idempotent, two-way reconciliation, THROW on mismatch) |

A separate source ID is used because the v2 loader and S08 script assert exact row counts for their own ID (as in the [ev-incentives worked example](../../ev-incentives/gap-recovery/README.md)). The resolutions are **not applied to the v2 rows in SQL**: the v2 files stay certified, and the resolved values are a documented condition of use. Amounts are kept as printed (CG-021); DM 2000 funding in lire is not loaded (CG-022). [test_gap_recovery.py](test_gap_recovery.py): 16/16 checks ([report](processed/S05_GAP_RECOVERY_QA_REPORT.json)), including v2 fingerprints unchanged, deterministic rebuild, every quote in its raw text, exact-key corrections and a mutation check (an edited amount fails the rebuild check).

## P06 — cumulative SQL gate (2026-12-03)

[run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) in a disposable SQL Server 2022 container (RTM-CU28, 16.0.4325.4; random password in the container environment only; no published port; removed on exit): schema 001, 048-051, 059 and the v2 loader twice; additive loader twice; [validate_gap_recovery.sql](validate_gap_recovery.sql); v2 loader rerun; ev-incentives loader; v2 S08; additive checks again; ev-incentives source-filtered S08; one negative check (altered additive amount rejected). Exit 0, [log](processed/P06_SQL_RUN.log). Measured interaction (CG-024): the unfiltered ev-incentives check `known_before_first_publication` (2018-12-30) would count 1 charging-grants v2 row and 1 additive row, because the views are not filtered by source.

## P07 — additive certification

[CERTIFICATION_GAP_RECOVERY.md](CERTIFICATION_GAP_RECOVERY.md).
