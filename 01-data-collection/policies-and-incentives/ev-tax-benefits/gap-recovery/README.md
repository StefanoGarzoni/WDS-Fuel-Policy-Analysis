# ev-tax-benefits post-S09 recovery (P01-P07, 2026-12-03)

[ev-tax-benefits](../README.md) · [S09 v2 certificate](../CERTIFICATION.md) · [discrepancies](../DISCREPANCIES.md) · [protocol](../../../POST_S09_RECOVERY.md)

Additive workspace for the post-S09 gates. **Nothing certified in S09 v2 is changed**: `raw/`, the two processed CSVs, the loader and the v2 scripts keep their bytes. This directory is not a dataset of its own. New originals go to `gap-recovery/raw/<UTC>/`, not `../raw/`, because the certified v2 test pins `../raw/` to exactly its two snapshot folders.

## P01 — baseline (completed)

[P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) (first freeze, unchanged) and [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json) (after the new ledger issues were recorded), both from [build_p01_baseline.py](build_p01_baseline.py) at HEAD `47b0372`. The script is read-only and never overwrites a baseline.

| Check | Result |
| --- | --- |
| Certified exports | 22 benefits, 12 events. S06 fingerprints equal the git blobs (LF). Working copies differ by CRLF only (DISC-EVT-008) |
| Raw inventory | 64/64 manifest files equal their SHA-256 as git blob and in the working tree; 3 access blocks per run, as documented |
| Duplicates | 0 physical, 0 natural-key. Semantic repeats: L. 449/1997 lett. b (6 versions, same wording; rows are versions, not independent observations), Piemonte V1/V5 and V9/V13/current (same typed values, different wording) |
| Validity chains | DPR 39/1953 1953-02-25 →, L. 449/1997 1998-01-01 →, IT-21 2004-05-18 →, IT-23 2019-10-23 →, IT-TN 2025-01-01 →, ES 2004-03-10 →: no gap, no overlap. DE: 2 undated current rows |
| Conflicting vintages / date arithmetic | None; enacted ≤ gazette ≤ effective holds for every event |
| Event dates | `announced_date` empty for 12/12 (no act states an announcement); `gazette_publication_date` and `public_known_date` empty for 4/12 (DISC-EVT-010) |
| Geography | 3 of 21 Italian ownership-tax bodies covered (IT-21, IT-23, IT-TN); IT-25 and IT-BZ blocked; 16 not assessed. FR blocked. 0 parking rows |
| Publication | 3 SQL run logs ignored by git (DISC-EVT-007, local fix in `../.gitignore` and `../.gitattributes`); README cited stale logs (DISC-EVT-009, fixed) |

Open issues with a quantified gap: DISC-EVT-001, 002, 005, 007, 008, 010.

## P02 — bounded search of the exact gaps (2026-12-03)

Web searches and single read-only probes on 2026-12-03 (user agent `research-data-collector`; probe copies in a temporary folder, not in `raw/`). A secondary page is used only to find an official one, never for a value.

| Gap | Searched (official paths first) | Finding | Disposition |
| --- | --- | --- | --- |
| DISC-EVT-010, Piemonte event dates | Arianna act pages of the three URNs already in the events (`…legge:2004-05-14;9`, `…2017-11-22;18`, `…2023-11-30;33`) | Each page prints the B.U.: "(B.U. 18 maggio 2004, n. 19)", "(B.U. 23 novembre 2017, 1° suppl. al n. 47)", "(B.U. 30 novembre 2023, 3° suppl. al n. 48)", and each act "entra in vigore il giorno della sua pubblicazione", equal to the certified effective dates | **Acquire** the three pages; fill gazette and public-known dates (P05) |
| DISC-EVT-010, DE event | `recht.bund.de` (timeout; robots 403), `bgbl.de` (302 to the same service) | Still blocked | **Open** (DISC-EVT-002) |
| DISC-EVT-002, DE history | as above | Still blocked; gesetze-im-internet serves only the current text | **Open**, not bypassed |
| DISC-EVT-005, Lombardia | NormeLombardia, one request | 245-byte rejection (WAF) | **Open**, not bypassed |
| France | Légifrance, one request | HTTP 403 | **Open**, not bypassed |
| Bolzano | `lexbrowser.provinz.bz.it/robots.txt` | `Disallow: /` | **Excluded**, not crawled |
| DISC-EVT-001, Piemonte duration | 1 web search on regione.piemonte.it / Arianna | The regional tax page "Esenzioni per autoveicoli elettrici …" (official, administrative summary) calls the electric exemption permanent; no authentic interpretation or later amending act found | **Snapshot as evidence only**; a summary page is not the act (S01 accuracy rule), so the duration stays NULL |
| 16 regions not assessed | 2 web searches (one open, one restricted to the Marche and Campania domains); secondary summaries used only to find official pages | **Campania (IT-72)**: l.r. 3 agosto 2020 n. 36 art. 5 c. 1 (BURC n. 157 of 3 Aug 2020): exemption "per un periodo di sette anni in caso di alimentazione esclusivamente elettrica" for new cars replacing a scrapped Euro 0-4; l.r. 29 giugno 2021 n. 5 art. 8 c. 1 only adds c. 3 bis (methane conversion grant); l.r. 28 dicembre 2023 n. 24 art. 1 replaces art. 5 from 2024-01-01 (art. 35): "otto anni (novantasei mesi) in caso di alimentazione esclusivamente elettrica o ad idrogeno", M1, Euro 6, ≤ 100 kW, natural persons; l.r. 30 dicembre 2024 n. 25 changes only c. 2. Texts on regione.campania.it (non-authentic consolidations; the BURC prevails; reuse: official acts carry no copyright, portal "Copyfree" with source citation; robots allows `/normativa/userFile/`). **Marche**: official pages cite only the national DPR 39/1953 art. 20 rule for electric cars | **Acquire** Campania; Marche: no own electric rule found on its official pages (no row; national rows apply; not a proven absence). The other 14 regions remain not assessed |

## P03 — complementary review

| Candidate | Relevance | Decision |
| --- | --- | --- |
| Campania art. 5 c. 1, 2020 and 2024 wordings | New region, EV-specific benefit longer than the national one, conditional on scrappage (RQ1-RQ3) | **Include**: 2 benefit rows, 2 events |
| Campania art. 5 c. 2 (after the exemption, one quarter of the tax "dovuto per un'auto a benzina di pari cilindrata") | Its base is a petrol car's tax, not the ordinary tax of the vehicle, so it does not fit `payable_share` | **Kept in the text only**, not typed |
| Campania hybrid and methane terms in the same comma | Outside the electric scope of v2 | **Exclude** (unchanged scope decision) |
| National decree-law of 17 September 2026 (exemption for new cars up to 80 kW, payments due in 2027; found only in secondary press) | Ownership-tax benefit, but not for low-emission vehicles; possibly relevant to fuel demand | **Defer: owner scope decision** (not verified on an official source in this round) |
| Piemonte regional tax page | Administrative reading of DISC-EVT-001 | **Evidence only**, not transcribed |
| Other 14 regions, municipal parking, registration-tax (IPT) benefits | One legal database per region or municipality; disproportionate for this round | **Defer** with the reasons already in [S02](../S02_SOURCE_ASSESSMENT.md) |

## P04 — acquisition (2026-12-03)

One batch with [acquire_gap_recovery.py](acquire_gap_recovery.py): snapshot `raw/20261203T161641Z/` (12 files saved with the expected HTTP status, 3 access blocks re-checked and recorded without a body), manifest [SNAPSHOT_MANIFEST_20261203T161641Z.csv](raw/SNAPSHOT_MANIFEST_20261203T161641Z.csv) (SHA-256 `804a0c44…`; SHA-256, size, source and final URL, UTC retrieval time, HTTP status and content type per file; every file re-hashed equal). Files: three Arianna act pages (l.r. 9/2004, 18/2017, 33/2023), the Piemonte tax page (evidence only), four Campania texts (l.r. 36/2020 testo storico and vigente, l.r. 24/2023 vigente, l.r. 5/2021 vigente), Campania legal notes and robots files (the `servizi-digitali` host answers 404 for robots.txt: no rule). No existing raw file was touched; no access restriction was bypassed.

## P05 — additive normalization (2026-12-03)

`python -I gap-recovery/build_gap_recovery.py` (from the dataset folder; needs `pdftotext`) writes, deterministically and without network or SQL:

| Output | Content |
| --- | --- |
| [processed/gr_policy_benefits.csv](processed/gr_policy_benefits.csv) | Companion source `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY` (slug `ev-tax-benefits-gap-recovery`): Campania (IT-72) l.r. 36/2020 art. 5 c. 1, 7 years, 2020-08-18 → 2023-12-31 (entry into force "quindici giorni dopo" BURC n. 157 of 2020-08-03, `STATED_ENTRY_INTO_FORCE_RULE`); l.r. 24/2023 art. 1, 8 years, 2024-01-01 → (stated). Both `payable_share` 0, flagged `CONDITIONAL_ON_SCRAPPING_EURO0_4`; the 2024 row also `ALSO_HYDROGEN` and `CONSOLIDATED_TO_LR_CAM_25_2024` (DISC-EVT-011) |
| [processed/gr_policy_events.csv](processed/gr_policy_events.csv) | `IT72_LR_36_2020` (enacted and BURC 2020-08-03, effective 2020-08-18) and `IT72_LR_24_2023` (enacted 2023-12-28, effective 2024-01-01, gazette not printed) |
| [processed/gr_date_resolutions.csv](processed/gr_date_resolutions.csv) · [corrections.json](corrections.json) | DISC-EVT-010: 9 exact-key NULL fills (gazette date, public-known date, basis) of the three v2 Piemonte events, each with evidence SHA-256 and the printed quote. **Not applied in SQL** |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | Additive loader generated with the v2 `load_block` (insert-only, two-way reconciliation, THROW on mismatch or count) |

A separate source ID is used because the v2 loader and S08 script assert exact counts for their own ID, as in the ev-incentives and charging-grants examples. No new table, column or migration: 058 and 060 already hold the rows (`STATED_ENTRY_INTO_FORCE_RULE`, `STATED_EFFECTIVE_DATE`). [test_gap_recovery.py](test_gap_recovery.py): 10/10 ([report](processed/S05_GAP_RECOVERY_QA_REPORT.json)). The tests check that the v2 fingerprints are unchanged, that `raw/` still holds two folders, and that the snapshot hashes, sizes and blocks match. They also check the deterministic rebuild, a mutation check, keys and lineage, and that every text part occurs in its snapshot and every typed value is stated. Finally they check the Campania chain and the exact-key quoted fills. The 17 v2 tests still pass.

## P06 — cumulative SQL gate (2026-12-03)

[run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) in a disposable SQL Server 2022 container (RTM-CU28, 16.0.4325.4; random password in the container environment only; no published port; removed on exit), exit 0, [log](processed/P06_SQL_RUN.log). Steps:
- the additive loader alone on 001/049/058/060;
- 001, 048-051, 058, 060, then the ev-incentives, v2 and additive loaders, twice (second pass inserts 0);
- [validate_gap_recovery.sql](validate_gap_recovery.sql), 22/22;
- the unchanged v2 S08, 26/26, with the additive rows present;
- the v2 loader rerun (0 inserted, 22/12 reconciled);
- one negative check (an altered duration is rejected).

## P07 — additive certification

[CERTIFICATION_GAP_RECOVERY.md](CERTIFICATION_GAP_RECOVERY.md). Dataset marked post-S09 reviewed in the [dataset README](../README.md); one dated note added to the v2 certificate.
