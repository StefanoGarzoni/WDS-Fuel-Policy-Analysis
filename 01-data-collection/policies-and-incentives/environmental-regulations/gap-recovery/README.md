# environmental-regulations post-S09 recovery (P01-P07, 2026-12-03)

[environmental-regulations](../README.md) · [S09 v1 certificate](../CERTIFICATION.md) · [discrepancies](../DISCREPANCIES.md) · [protocol](../../../POST_S09_RECOVERY.md)

Additive workspace for the post-S09 gates. **Nothing certified in S09 v1 is changed**: the files fingerprinted in the v1 certificate keep their bytes, and `raw/` only gains new snapshot folders. This directory is not a dataset of its own.

## P01 — baseline (completed 2026-12-03)

[P01_BASELINE_20261203.json](P01_BASELINE_20261203.json), built read-only by [build_p01_baseline.py](build_p01_baseline.py) at HEAD `47b0372` (re-runnable; never overwrites a frozen baseline, it writes `_r2`, `_r3`...).

| Inspection | Result |
| --- | --- |
| Certified exports | 17/17 v1 fingerprints equal the working files; the 11 tracked ones also equal their git blob. `processed/S07_S08_SQL_RUN.log` was not in git (root `.gitignore` `*.log`, ENV-012) |
| Raw inventory | 74 files, 22,656,820 bytes, 74/74 `ok`, tracked, git blob = manifest SHA-256 |
| Duplicates | 0 full-row and 0 natural-key duplicates in events (35), obligations (65), act inventory (85), certified IDs (98) |
| Semantic repeats | 6 groups: four Directive 2005/55/EC rows restate Directive 1999/96/EC dates (ENV-005); two Italian rewordings keep the same date (Law 190/2014 c. 232 by L. 157/2019; DL 121/2023 option by L. 105/2025; ENV-008) |
| Conflicting vintages | 2 chains: bus Euro 2 (2023-01-01, 2024-01-01, 2024-01-31; ENV-006) and Euro 5 regional plan (2025-10-01, 2026-10-01, 2027-10-01). Both are legal postponements kept as separate wordings, not errors |
| Nulls and zeros | 1 null `application_date` (D.Lgs. 187/2021 first period, the provision states none); 2 null shares (ENV-002); no zero share; `announced_date` null for all 35 events (proposals not acquired) |
| Arithmetic and order | 6/6 wording chains end the day before the next wording; 65/65 rows known no earlier than their setting act; end ≥ start; repeals have evidence; shares in (0, 100]; 35/35 events published on or after enactment. Two ordering findings: Directive 1999/96/EC B2 rows apply after the act's repeal (ENV-011, explained) |
| Temporal coverage | Events 1970-03-20 to 2026-11-19; obligations apply 1992-07-01 to 2031-07-01; **no obligation applies before 1992 and no Italian act is before 2014** |
| Documentation | CERTIFICATION.md cites an "S09 re-verification note" that does not exist (ENV-013) |

Open issues quantified: ENV-001 (14 Italian rows, 18 Italian events non-authentic), ENV-002 (2 rows without shares; 3 graphic-only annex pages), ENV-004 (8 pre-2005 directives with Cellar-only entry into force), ENV-007 (50 related acts: 47 CELEX documents, 3 accession-treaty codes), ENV-008 (88 Law 190/2014 versions not acquired), ENV-009 (4 EU base acts event-only; no obligation before 1992; no Italian act before 2014).

## P02 — bounded search of the exact gaps (2026-12-03)

Searches and probes on 2026-12-03 (16:10-16:15 UTC); nothing was saved to `raw/` in P02. Official sources only for values; secondary results were used as leads.

| Gap | Searched | Finding | Disposition |
| --- | --- | --- | --- |
| ENV-007, 47 related CELEX acts | Cellar content negotiation probes (`curl`, Accept XHTML then HTML) on 31993L0059, 32003L0076, 32008R0692, 32018R0858 | Each act has exactly one rendition: XHTML (200) and HTML 404, or the reverse. Same documented interface and terms as v1 | **Acquire all 47** in one batch (XHTML first, HTML after a 404) and scan them for changes to the extracted provisions and for further dated obligations (P04-P05). The 3 accession-treaty codes are **excluded**: they adapt acts to new Member States, not Italian dates |
| ENV-007, acts newer than the v1 query | v1 relations query | Cellar may record amendments published after 2026-12-01 | **Re-run** the identical relations query under a new name |
| ENV-002, D.Lgs. 187/2021 shares | 1 web search; Normattiva act page in raw (`GU n.284 del 29-11-2021 - Suppl. Ordinario n. 40`); HEAD on `gazzettaufficiale.it/eli/gu/2021/11/29/284/so/40/sg/pdf` | Official GU PDF online (200, 2,488,707 bytes, `20211129_284_SO_040.pdf`); a secondary site reports 38.5 % for light vehicles (not used) | **Acquire** the GU supplement; values only if its text layer prints them |
| ENV-001, authenticity | Act pages in raw: DL 121/2023 `GU n.213 del 12-09-2023`, DL 167/2026 `GU n.225 del 28-09-2026` | The two acts whose own text sets the Euro 5 dates (2023 original; 2026 postponement to 2027) are in short GU issues | **Acquire** both issues to check the Normattiva wording against the authentic text. Other Italian acts (Law 190/2014 SO 99, conversion laws) **deferred**: large issues, the wordings are amendment instructions, value low |
| ENV-009, Italian acts before 2014 | 1 web search (national bans, ministerial criteria) | Found only: DM Ambiente 23 ottobre 1998 (criteria for municipal traffic limits; ARPA copy, secondary); MIT exemption decrees of 3 Nov 2016, 5 Feb 2020, 24 Jan 2022 n. 17 (exclusions from the bans already encoded) | **Exclude** the 1998 criteria (they govern municipal measures: [local-emission-zones](../../local-emission-zones/README.md)); **defer** the exemption decrees (ENV-009 exclusion kept). No national pre-2014 restriction found in this bounded search: an unverified negative, not a proven absence |
| ENV-008, Law 190/2014 versions 2-43, 46-91 | v1 cumulative amendment notes | Only DL 124/2019 (conv. L. 157/2019) modifies c. 232; both are represented | **Exclude**: 88 downloads would not change a row |
| ENV-004, notification dates | — | Notifications of pre-1992 directives are not published by the Publications Office | **Exclude**: stays open |
| Freshness of Italian wordings | — | v1 acquired on 2026-12-01 | **Re-fetch** the DL 121/2023 and DL 121/2021 act pages to detect newer article versions |
| Gazzetta reuse terms | `https://www.gazzettaufficiale.it/robots.txt` | Returns a "Pagina non trovata" page: no robots rule; the PDFs are public, no login | Acquire, as in the charging-grants P04 precedent; reuse terms not separately verified (ENV-001 unchanged) |

## P03 — complementary review

| Candidate | Relevance to RQ1-RQ4 | Decision |
| --- | --- | --- |
| Amending acts of the base acts (ENV-007) | Changes to extracted dates; binding dates for vehicle classes not yet covered, including pre-1992 years | **Include**: acquire, scan; transcribe only material dated obligations |
| D.Lgs. 187/2021 annex shares (ENV-002) | Italian procurement targets (RQ2) | **Include** if printed as text |
| Euro 6 sub-steps (6c, 6d-TEMP, 6d) in implementing Regulations (EC) 692/2008 and (EU) 2017/1151 and their amendments | High for diesel registrations and fleet (RQ2-RQ3) | **Defer**: dates sit in annex tables of implementing acts amended many times; a dedicated table parser and a scope decision (implementing acts were not in S01) are needed. 692/2008 itself is acquired in this batch |
| Fuel-quality rules (Directive 98/70/EC and amendments) | Direct for fuel prices, but they regulate fuels, not vehicles | **Defer: owner scope decision** (outside the S01 boundary) |
| Two- and three-wheel timetables (97/24/EC, Regulation 168/2013 annex IV) | Low for car fuel demand | **Defer** (ENV-009) |
| Ministerial exemption decrees | Condition notes only | **Defer** (ENV-009) |
| Municipal/regional measures, DM 23 ottobre 1998 criteria | Owned by local-emission-zones | **Exclude** |

## P04 — acquisition (2026-12-03)

One batch with [acquire_gap_recovery.py](acquire_gap_recovery.py), 16:13:52-16:16:19 UTC: snapshot `raw/20261203T161352Z/`, **54 files, 51,853,431 bytes**, manifest [SNAPSHOT_MANIFEST_20261203T161352Z.csv](../raw/SNAPSHOT_MANIFEST_20261203T161352Z.csv) (SHA-256 `0cf5784a56fb…`; v1 columns plus `http_status`), every file re-hashed equal to its manifest SHA-256 and size. All 75 requests are logged in [ACQUISITION_ATTEMPTS_20261203T161352Z.csv](../raw/ACQUISITION_ATTEMPTS_20261203T161352Z.csv) (SHA-256 `bf22f8b31aa4…`), which the v1 manifest glob does not read. File names start with `gr_` so that no stem collides with v1.

| Group | Files | Result |
| --- | ---: | --- |
| 47 related CELEX documents (Cellar) | 47 | 26 XHTML; 21 HTML after a logged 404 on XHTML |
| Cellar relations query (same text as v1) and its CSV result | 2 | **Identical** to the 2026-12-01 result: no new amending act recorded |
| Gazzetta Ufficiale PDFs: SO n. 40 to GU n. 284/2021 (D.Lgs. 187/2021), GU n. 213/2023 (DL 121/2023), GU n. 225/2026 (DL 167/2026) | 3 | Official PDFs, no login |
| Normattiva act pages of DL 121/2023 and DL 121/2021 | 2 | **Same article versions** as v1 (art. 1: v1-v5; art. 4: v1-v7) |
| `gazzettaufficiale.it/robots.txt` | 0 | HTTP 404 (logged): no robots file |

No access restriction was bypassed. The v1 tests still pass with the new snapshot present (22/22, byte-identical rebuild).

## P05 — additive normalization (2026-12-03)

`python -B gap-recovery/build_gap_recovery.py` (from the dataset folder; needs `pdftotext`, xpdf 4.00 here) writes, deterministically and without network or SQL:

| Output | Content |
| --- | --- |
| [processed/gr_events.csv](processed/gr_events.csv) | 14 legal events of the companion source `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY`: 13 EU amending acts (1974-2008) and D.Lgs. 187/2021 from the authentic Gazzetta. Entry into force only where the act prints the n-th-day rule (6 acts); the older directives take effect on notification (null) |
| [processed/gr_obligations.csv](processed/gr_obligations.csv) | 33 obligations: 11 binding refusals of the EEC type-approval document 1975-1994 (74/290, 77/102, 78/665, 83/351, 88/76 by engine size, 88/436 particulates), 6 type-approval refusals and 8 registration/first-registration bans 1993-2007 (93/59, 96/44, 96/69, 98/77 LPG/NG, 2001/27 heavy-duty, 2002/80), the 715/2007 art. 10(6) PM 4.5 mg/km dates inserted by Regulation 692/2008 (2011-09-01, 2013-01-01), and the 6 Italian procurement shares of Tabella 3 |
| [processed/gr_amendment_scan.csv](processed/gr_amendment_scan.csv) | Disposition of all 50 v1 `NOT_EXTRACTED` acts: 13 transcribed (1 partly), 3 no change to extracted dates, 1 relative dates, 6 no dated obligation, 2 OBD and 3 implementing deferred, 10 two/three-wheel deferred, 8 out of scope (framework, CO2, horizontal), 1 text not available (ENV-015), 3 accession acts excluded |
| [processed/gr_authenticity_checks.csv](processed/gr_authenticity_checks.csv) | 5 v1 Italian rows checked against the Gazzetta: 2 wordings identical after typographic normalization (DL 121/2023), the 2027-10-01 date confirmed by DL 167/2026, 2 procurement periods confirmed (ENV-001) |
| [processed/gr_snapshots.csv](processed/gr_snapshots.csv) | 17 snapshots registered for the companion source (texts and repeal evidence) |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | Additive loader generated with the v1 pattern (idempotent, every loaded column reconciled with binary collation, THROW on mismatch or count) |

Rules: only binding, dated, vehicle-level provisions are transcribed; permissive provisions ("possono rifiutare", "possono vietare") are not encoded. No Euro label is assigned that the text does not write. Repeal dates only where the repealing text (715/2007 art. 17, 2005/55/EC annex IX part A, Regulation 2024/1257) names the act. **No v1 value is changed and no correction is applied**; there is no `corrections.json` in this workspace. A separate source ID is used because the v1 loader and S08 script assert exact counts and the absence of other sources in `wds.vehicle_regulation_obligations`. No new DDL: 049 and 053 are reused (migration 070 not needed).

[test_gap_recovery.py](test_gap_recovery.py): **14/14** ([report](processed/S05_GAP_RECOVERY_QA_REPORT.json)): v1 fingerprints (17) unchanged and v1 rebuild byte-identical, new manifest and attempts log, deterministic rebuild, every quote in its cited snapshot and every date and share inside its quote, keys and lineage, event dates, verb supports type, repeals named by the repealing text, cross-source equality of the Tabella 3 shares with Directive 2019/1161 (Italy), documented restatements (2002/80 repeats the 98/69 row B ban dates; 2001/27 art. 2(3) the 1999/96 row A date), scan coverage, authenticity checks, mutation checks (an edited share or date fails the build).

**Do not count rows as policy shocks:** 88/76 and 96/69 split one paragraph into several rows; 2002/80 and 2001/27 repeat earlier dates.

## P06 — cumulative SQL gate (2026-12-03)

[run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) in a disposable SQL Server 2022 container (RTM-CU28, 16.0.4325.4; random password in the container environment only; no published port; removed on exit), exit 0, [log](processed/P06_SQL_RUN.log):

1. Migrations 001, 048-051, 053 and the ev-incentives and v1 loaders twice (35 events, 65 obligations); **v1 S08 21/21** before the additive rows.
2. Additive loader twice (`LOADED snapshots=17 events=14 obligations=33` both times; every loaded column reconciled, counts asserted).
3. [validate_gap_recovery.sql](validate_gap_recovery.sql) **16/16**: counts; v1 and ev-incentives counts unchanged (77 events in total); every row joins its setting event; the 8 rows owned by a v1 act join the v1 event; D.Lgs. 187/2021 shares and periods equal the Directive 2019/1161 Italy rows and the event dates equal the v1 event; repeal after application; known-at returns 0 / 2 / 11 / 27 / 33 additive rows on 1974-06-14 / 1974-06-15 / 1991-08-29 / 2021-11-28 / 2021-11-29 and never a later publication; the v1 latest view is unchanged; keys and checks trusted.
4. v1 loader rerun with the additive rows present: passes.
5. Measured interaction (ENV-017): the unfiltered v1 S08 fails exactly its three source-unfiltered checks; the [source-filtered copy](validate_environmental_regulations_s08_source_filtered.sql) passes 21/21.
6. Negative checks: an altered additive date made the additive loader fail (33 rows after rollback); a missing setting event violated the foreign key.

Not tested: the full unified build with all migrations, persistent deployment, joins to registration or fleet series.

## P07 — additive certification

[CERTIFICATION_GAP_RECOVERY.md](CERTIFICATION_GAP_RECOVERY.md) (version `environmental-regulations-GR1`). The dataset is **post-S09 reviewed**; remaining source limits are listed there and in the [ledger](../DISCREPANCIES.md). Not committed or pushed (owner gate).
