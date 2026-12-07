# local-emission-zones post-S09 recovery (P01-P07, 2026-12-03)

[local-emission-zones](../README.md) · [S09 v1 certificate](../CERTIFICATION.md) · [discrepancies](../DISCREPANCIES.md) · [protocol](../../../POST_S09_RECOVERY.md)

Additive workspace for the post-S09 gates. **Nothing certified in `local-emission-zones-S09-v1` is changed**: the three processed CSVs, the loader, the scripts and `raw/` keep their bytes. This directory is not a dataset of its own. Scope stays "Lombardy regional acts only" (owner decision, 2026-12-03).

## P01 — baseline (completed)

[P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) (first freeze, unchanged; its "conflicting vintages" counted each act's own start date as a conflict) and [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json) (completed), both from [build_p01_baseline.py](build_p01_baseline.py) at HEAD `47b0372`. The script asserts its own findings against the certificate and the S05 report and never overwrites an earlier freeze.

| Inspection | Result |
| --- | --- |
| Certified files | 13 of 13 fingerprints in the [certificate](../CERTIFICATION.md) match the working copy; all tracked non-documentation files equal their git blob |
| Raw inventory | 47 stored files, all equal to their manifest SHA-256 and size, none unlisted; 12 manifest rows not stored (11 excluded links, 1 failed request, LEZ-002); two byte-identical pairs (DGR 3606 act and annex, linked twice) |
| Rows | 67 rules / 23 condition sections / 560 list rows, as in S05 |
| Physical duplicates, natural-key duplicates | 0 / 0 |
| Nulls | `announced_date` 67/67 (no act states one); `effective_date` 16 (6846 annex, LEZ-003); `replacement_effective_date` 39; clock times 20 (all-day rules and restated rows) |
| Zeros | 22 rows with `euro_class` 0: a class label, not a measurement |
| Semantic repeats | 20 regimes; 16 appear in more than one act; **43 annex rows restate an earlier act**; 8 condition texts are identical across acts. Never count or sum rows across acts |
| Conflicting vintages | 4: Euro 4 diesel cars winter-only in 3606, all year from 1008; Euro 5 diesel M1, M2/N1/N2, N3/M3 area and dates changed between 2634 and 4843 (recitals of 6846). All are documented changes of the rule, not data errors |
| Arithmetic | 5/5: Fascia 1 positions 1-207; Fascia 2 1-354 without 280 (LEZ-012); 207 + 353 = 560; 4843 Euro 5 dates = 2634 + 1 year; certified filters select 48 rules and 17 conditions |
| Coverage | Enacted 2020-09-28 to 2026-09-28; stated starts 2021-01-11 to 2027-10-01. **Nothing before DGR 3606/2020** although the requested start is 1970-01-01 (LEZ-015) |
| Publication time | No row has a public-known date; `access_restrictions_known_at` uses retrieval 2026-12-01 only (LEZ-016) |
| Publication of proof | `processed/S07_S08_SQL_RUN.log` (certificate fingerprint `dab0049b…`) is ignored by git through the root rule `*.log` and has never been committed (LEZ-014) |

Every open ledger issue has a quantified entry under `gaps` in the r2 baseline.

## P02 — bounded search of the exact gaps (2026-12-03)

Web searches and direct reads on 2026-12-03 (UTC). Downloads in this step went to a scratch folder only, never to `raw/`; the files used later were downloaded again in P04. Search-result summaries were never used as evidence.

| # | Query or read | Result |
| --- | --- | --- |
| Q1 | web: `DGR 4843 28 luglio 2025 BURL Lombardia limitazioni traffico Euro 5 allegato 1` | Regional page; municipal copies on `baranzate-api.municipiumapp.it` (act with annexes; regional cover letter); press |
| Q2 | web: `DGR 6846 28 settembre 2026 Lombardia BURL pubblicazione rinvio Euro 5 diesel` | Only the act already in raw; no BURL date |
| Q3 | web, `servizirl.it`, `regione.lombardia.it`: `"4843" "28 luglio 2025" Bollettino Ufficiale Regione Lombardia serie ordinaria ...` | Regional page; **official FAQ "aggiornamento 28 luglio 2025"** on the regional host |
| Q4 | web, `regione.lombardia.it`, `servizirl.it`, `lombardianotizie.online`: `"Allegato 1" "4843" ...` | The same `wps/wcm/connect` annex URL that failed at S03 |
| Q5 | web: `"D.g.r. 28 luglio 2025 - n. XII/4843"` | Nothing relevant |
| Q6 | web: `"D.g.r. 28 settembre 2026 - n. XII/6846" OR "XII/6846" Bollettino Ufficiale Lombardia` | Nothing relevant |
| Q7 | web: `Regione Lombardia DGR 2008 limitazioni circolazione veicoli Euro 0 Euro 1 diesel fascia 1 ... delibera 7635` | Secondary sources only name earlier regional acts (DGR 7635/2008, 9958/2009, 2578/2014); no official text found |
| R1 | `consultazioniburl.servizirl.it`: `robots.txt` 404; `/ConsultazioneBurl/` is an Angular application whose search API sends an `ACTIVCRED` credential header | **Not used**: calling an undocumented API with a credential header could bypass an access control. BURL issues need the owner's manual retrieval |
| R2 | Official annex URL of LEZ-002, one GET | Redirects to `https://www.regione.lombardia.it/404` (HTTP 200 HTML page): the file is no longer on the regional host |
| R3 | Raw `20261201T170940Z`: text of the five acts, FAQ November 2026 and the regional page searched for "BURL", "Bollettino", "pubblicat", "vigore" | No BURL issue number or publication date for any act |
| R4 | Municipal copy `dgr-4843_2025-e-allegati.pdf` (scratch) | The whole text of the official act in raw (`35_2_DGR_4843_del_28-07-2025.pdf`, 19,459 characters after whitespace normalization) is its **exact prefix**; it continues with "ALLEGATO 1 alla DGR n. 4843/2025" and the other annexes. Host `robots.txt`: 404 |
| R5 | Municipal copy `rl_rlaoot1_2025_2662.pdf` (scratch) | Letter of Regione Lombardia, DG Ambiente e Clima, "AI COMUNI DI FASCIA 1", sending DGR 4843 "(in Allegato)" |

| Gap | Finding | Disposition |
| --- | --- | --- |
| LEZ-002 (4843 Annex 1) | Gone from the regional host (R2). Available as the copy the Region sent to the municipalities, republished by Comune di Baranzate (R4, R5) | **Acquire** in P04 as an alternate path: the act part must stay text-identical to the official act; rows keep a flag naming the municipal copy |
| LEZ-003, LEZ-016 (BURL dates) | Not stated in any acquired or found document; BURL search not usable without its credential API (R1) | **Owner handoff**: one manual BURL session for the issues carrying DGR 3606/2020, 1008/2023, 2634/2024, 4843/2025, 6846/2026 |
| LEZ-015 (before 2020) | Earlier regional acts exist (Q7, secondary); official texts are in the BURL | **Owner handoff** in the same BURL session; nothing loaded; stays unsearched in official sources |
| LEZ-006 (exclusion changes) | Resolvable by text comparison once 4843 Annex 1 is acquired | **Resolve** in P05 |
| LEZ-001 | Out of the owner-accepted scope | **Excluded by scope** |
| LEZ-004, LEZ-007, LEZ-009, LEZ-010, LEZ-012 | Source content; nothing new found | Unchanged |
| LEZ-005, LEZ-011 | Earlier list vintages and road geometry: not searched further (see P03) | Deferred |
| LEZ-013 | Unchanged; note for the owner: art. 5 of Italian law 633/1941 excludes "testi degli atti ufficiali dello Stato e delle amministrazioni pubbliche" from copyright. This is a pointer for the owner's review, not a legal conclusion | Owner review |
| LEZ-014 | Repository rule | Fix at P07 |

## P03 — complementary review

| Candidate | Relevance to RQ1-RQ4 | Decision |
| --- | --- | --- |
| DGR 4843 Annex 1 (municipal copy) | The 2025 regime (RQ1, RQ2); its own Euro 5 calendar and hours; attribution of exclusion changes (LEZ-006) | **Include** |
| Regional cover letter to Fascia 1 municipalities (2025) | Authenticity chain of the copy; names the five Fascia 2 municipalities over 30,000 | **Include** as evidence only; no rows |
| Official FAQ "aggiornamento 28 luglio 2025" | Independent official cross-check of the 4843 Euro 5 calendar; FAQ are never a value source (S04 rule) | **Include** as cross-check only |
| BURL issues (5 acts) and pre-2020 regional acts | RQ4 publication dates; RQ1 history | **Defer: owner handoff** (credential-gated search application) |
| Allegato 2 of DGR 6846 (agreement with Comune di Milano, LEZ-007) | Milan alternative scheme | **Exclude**: municipal scope, not offered on the regional page |
| Milan Area B / Area C, other regions | — | **Exclude** (owner scope decision) |
| Temporary smog-episode measures | Event-driven, not permanent rules | **Exclude** (S02 selected scope) |
| Earlier zone-list vintages, DGR 2578/14 list, ISTAT population for the over-30,000 filter | Zone history; filter | **Defer**: the five municipalities over 30,000 are named in official text; list history needs BURL/older pages |
| Copies of DGR 1008 and other acts on municipal sites | Redundant with official raw files | **Exclude** |
| Press, associations, forums | Not authoritative | **Exclude** |

## P04 — acquisition (2026-12-03)

One batch with [acquire_gap_recovery.py](acquire_gap_recovery.py): snapshot `gap-recovery/raw/20261203T161508Z/`, manifest [SNAPSHOT_MANIFEST_20261203T161508Z.csv](raw/SNAPSHOT_MANIFEST_20261203T161508Z.csv) with URL, final URL, how found, UTC retrieval time, HTTP status, SHA-256, size, content type and `Last-Modified`. 4 files stored, 1 URL recorded and not stored:

| Ref | File | HTTP | SHA-256 (first 12) | Bytes | Note |
| --- | --- | ---: | --- | ---: | --- |
| G01 | `01_dgr-4843_2025-e-allegati.pdf` | 200 | `0f9b48922935` | 866,872 | Municipal copy of DGR 4843/2025 with annexes; `Last-Modified` 2025-09-17; same bytes as the P02 probe |
| G02 | `02_rl_rlaoot1_2025_2662.pdf` | 200 | `ccde1142da14` | 362,940 | Regional cover letter to Fascia 1 municipalities |
| G03 | `03_FAQ_aggiornamento_28_luglio_2025.pdf` | 200 | `b1697a1c14db` | 139,017 | Official regional host; `Last-Modified` 2026-01-13 |
| G04 | `04_baranzate_robots.txt` | 404 | `a5204c38ae77` | 146 | No robots file on the municipal host (access evidence) |
| — | official Annex 1 URL (LEZ-002) | 200 after redirect | — | — | Final URL `https://www.regione.lombardia.it/404`: recorded as failed, not stored |

The snapshot is in `gap-recovery/raw/`, not `../raw/`, because the certified v1 test asserts exactly 47 files under `raw/*/*` and the v1 normalizer reads every `raw/SNAPSHOT_MANIFEST_*.csv`; placing it there would break the certified regression. No existing raw file was touched. No access restriction was bypassed. Reuse: the municipal files are regional acts and letters (LEZ-013 applies; owner review before redistribution).

**Owner handoff (not executed, open):** one manual BURL session (the search application needs its own credential API) to save the BURL issues that publish DGR 3606/2020, 1008/2023, 2634/2024, 4843/2025 and 6846/2026, and the official texts of the earlier regional limitation acts (at least DGR 7635/2008, 9958/2009, 2578/2014, 2055/2019, 4173/2020 as cited). Save the files untouched in a new folder with their URLs and retrieval time.

## P05 — additive normalization (2026-12-03)

`python -B gap-recovery/build_gap_recovery.py` (from the dataset folder; needs `pdftotext`, no network, no SQL) reuses the certified v1 parser **in memory** (its functions, codes and checks; no v1 file is changed) and writes deterministically:

| Output | Content |
| --- | --- |
| [processed/gr_access_restrictions.csv](processed/gr_access_restrictions.csv) | 19 rules of DGR 4843/2025 Annex 1 (`G001`-`G019`): 16 `ANNEX_RULE` (start = BURL publication, not acquired: `effective_date` NULL) and 3 `ANNEX_SCHEDULED_RULE` for Euro 5 diesel M1 / M2-N1-N2 / N3-M3 (2026-10-01 / 2027-10-01 / 2028-10-01, Monday-Friday excluding mid-week holidays, 07:30-19:30, all year, urban areas of Milano, Brescia, Monza and Bergamo) |
| [processed/gr_access_restriction_conditions.csv](processed/gr_access_restriction_conditions.csv) | 6 verbatim condition sections of the same annex |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | Additive loader, same pattern as v1 (insert-only, two-way reconciliation, THROW on mismatch or count) |

**Design (S04).** No new entity, key or DDL: the rows fit `wds.access_restrictions` and `wds.access_restriction_conditions` of [054](../../../database/schema/054_access_restrictions.sql) with the v1 codes. A companion source `POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY` (slug `local-emission-zones-gap-recovery`) is needed because the v1 loader and S08 script assert exact row counts for their own ID (as in the ev-incentives and charging-grants examples). Lineage: `source_snapshot_sha256` = the municipal copy G01; `supporting_snapshot_sha256` = the official act in v1 raw (`86c8b59a…`), registered for the companion ID too. Flags: `MUNICIPAL_COPY_ANNEX` (16) and `MUNICIPAL_COPY_PLANNED_DATE_LATER_CHANGED` (3: postponed again by DGR 6846, LEZ-004). Migration number 073 was reserved and **not used**.

**QA (S05).** [test_gap_recovery.py](test_gap_recovery.py): **15/15** ([report](processed/GR_S05_QA_REPORT.json)); the 15 v1 tests still pass. Checks: the 15 v1 certificate fingerprints unchanged and v1 `corrections.json` empty; snapshot equal to its manifest, nothing unlisted; the official act text is the exact start of the municipal copy; the regional letter sends the act "(in Allegato)"; lineage; deterministic rebuild and a mutation check; counts, unique natural keys, NULL start for BURL-dependent rows; each label on its cited page; sections lose no annex text; the 16 base regimes equal 2634 and 6846; the Euro 5 calendar and area equal the 6846 recitals (v1 rows `SCHEDULE_RESTATED_BY_LATER_ACT`) and 2634 + one year; the official FAQ of July 2025 prints the same calendar; condition texts compared with 2634 and 6846.

**Findings.**
- **LEZ-006 resolved:** from 2634 to 4843 the exclusion text changes only typographically (bullet glyph, "gpl" to "GPL"). Both substantive changes (the gas/LPG exclusion for non-exclusive systems limited to petrol combinations; the four-stroke moped exclusion removed) first appear in **DGR 6846/2026**. MoVe-In, derogation, suspension and enforcement texts are identical in 2634, 4843 and 6846; the application area differs only in the Euro 5 bullet.
- **LEZ-002 partly resolved:** the annex text is acquired through an alternate path (municipal republication of the copy the Region sent to municipalities). Its start date still depends on the BURL (LEZ-003).
- No correction: the v1 rows are not wrong (their NULL hours mean "not stated in 6846"); `corrections.json` stays empty and no companion correction manifest is needed.

**Normalization (S06).** Same rules as v1 ([S06 notes](../processed/S06_NORMALIZATION_NOTES.md)): original labels, area wording and condition texts kept in Italian; one row per fuel; codes derived next to the printed text; unknown values NULL. Do not count rows across acts: all 16 base rules restate 2634.

## P06 — cumulative SQL gate (2026-12-03)

[run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) in a disposable SQL Server 2022 container (RTM-CU28, 16.0.4325.4; random password in the container environment only; no published port; removed on exit). Exit 0, [log](processed/P06_SQL_RUN.log):

| Step | Result |
| --- | --- |
| 001, 048-052, 054 and the ev-incentives, ecobonus-bookings and v1 loaders, twice | v1 67 / 23 / 560 inserted, then 0; reconciled both passes |
| Additive loader, twice | 19 / 6 inserted, then 0; two-way reconciliation |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | **22/22**: counts by record type; 2 snapshots; supporting snapshot = official act path; v1 counts unchanged; trusted constraints; NULL start only for the 16 BURL-dependent rules; Euro 5 calendar equal to the v1 restated rows (3); base regime equal to 2634 and 6846 (0 differences); 8 unchanged condition texts; nothing visible before retrieval, 19 after; ecobonus region join without fan-out with both sources present; 2 invalid updates rejected (error 547); certified additive filter selects 3 |
| v1 loader rerun and v1 S08 with the additive rows present | 0 inserted; **25/25** |
| Additive checks again | 22/22 |
| Negative check | Altered additive hour: loader rejected (reconciliation failed) |

No new DDL was needed; migration 073 stays unused.

## P07 — review and additive certification (2026-12-03)

[CERTIFICATION_GAP_RECOVERY.md](CERTIFICATION_GAP_RECOVERY.md), version `local-emission-zones-GR1`: 3 rows certified, 16 rules and 6 condition sections loaded and not certified. Publication fix for LEZ-014: the dataset `.gitignore` re-includes both SQL logs and `.gitattributes` keeps their bytes. The v1 certificate received one dated note line only. Ledger: LEZ-002 partly resolved, LEZ-006 resolved, LEZ-014 fixed locally, LEZ-017 new; LEZ-003, LEZ-015 and LEZ-016 wait for the owner's BURL session (P04 handoff). **Dataset post-S09 reviewed** with the source limits stated in the certificate. Not committed or pushed (owner gate).

Known limit of [build_p01_baseline.py](build_p01_baseline.py): it describes the state at HEAD `47b0372`; re-run after the P07 edit of the tracked `.gitattributes`, its self-check "non-doc file differs from HEAD" fails by design until that edit is committed.
