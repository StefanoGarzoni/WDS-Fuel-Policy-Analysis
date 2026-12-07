# afir-charging-mandates post-S09 recovery (P01-P07, 2026-12-03)

[afir-charging-mandates](../README.md) · [S09 v1 certificate](../CERTIFICATION.md) · [additive certificate GR1](CERTIFICATION_GAP_RECOVERY.md) · [discrepancies](../DISCREPANCIES.md) · [protocol](../../../POST_S09_RECOVERY.md)

Additive workspace for the post-S09 gates. **Nothing certified in S09 v1 is changed**: the processed CSVs, the loader, the scripts and `raw/` keep their bytes. This directory is not a dataset of its own. Work by an AI agent under the owner's approval of the whole P01-P07 run; no independent human review.

## P01 — baseline (completed)

[build_p01_baseline.py](build_p01_baseline.py) (read-only, no network, no SQL; never overwrites a baseline) at HEAD `47b0372`:

- [P01_BASELINE_20261203.json](P01_BASELINE_20261203.json): first freeze, kept unchanged. Its `P01-BYTES` entry is **wrong**: it read git's `text: unset` (the files are pinned `-text`) as "not pinned".
- [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json): the valid baseline; the byte-form check is explicit and asserted.

| Inspection | Result (r2) |
| --- | --- |
| Certified files | 11 fingerprinted files: committed blob and working copy both equal the certificate (LF; `-text` in [../.gitattributes](../.gitattributes)). The S07/S08 log equals its fingerprint locally but is **not in git** (root `.gitignore` `*.log`): AFIR-007 |
| Raw inventory | 134 `ok` manifest rows, 134 committed blobs and working copies equal to the manifest SHA-256 and size; no unlisted file; 5 failed rows, exactly the documented ones |
| Rows | 17 events, 87 obligations (76 EU, 11 IT), 48 inventory rows; certified-row list equals the obligation IDs; no physical duplicate, no natural-key or event-code duplicate, no zero target |
| Semantic repeats | 2 groups, both intended: the application date 2025-04-14 of 2025/645, 2025/655, 2025/671 (AFIR-005) and the repeal with effect from 2024-04-13 of three acts by AFIR Art. 25(1) |
| Conflicting vintages | 2, both modelled versions: Reg. 2018/732 application clause replaced by Reg. 2020/858; DL 76/2020 art. 57 c. 12 reworded by D.Lgs. 199/2021 (unit text changes, value 180 days) |
| Arithmetic | 10/10 pool power >= individual power x points; 20/20 consecutive minimum targets non-decreasing |
| Dates | signature <= publication <= entry into force for 17/17 events; `announced_date` empty for all (no proposal acquired); first act 2012-06-22, last 2025-04-02; deadlines 2016-11-18 to 2035-12-31 |
| 1970 to first act | No row fabricated; the bounded search is logged in the S02 coverage follow-ups (2026-12-03); unverified negative |
| Open ledger issues | AFIR-003, -005, -006, -IT-001, -IT-002, -IT-003, -IT-004, -IT-006, each quantified in `gaps` |
| New P01 gaps | AFIR-007 (log not publishable), AFIR-008 (EU corrigendum `32023R1804R(01)` and 11 citing acts not acquired; Italian candidates of AFIR-IT-003 not acquired) |

Event-driven grain: there is no periodic series, so "missing periods" means missing acts or provisions, listed above.

## P02 — bounded search of the exact gaps (2026-12-03)

Probes on 2026-12-03 between 16:12Z and 16:14Z with a generic client (`research-data-collector`), one request at a time; probe responses stayed outside the repository and are **not** evidence: every value used later comes from the P04 snapshot. Earlier searches of the same day are logged in the S02 coverage follow-ups ([EU](../S02_EU_SOURCE_ASSESSMENT.md#coverage-follow-up-s02-2026-12-03), [IT](../S02_IT_SOURCE_ASSESSMENT.md#coverage-follow-up-s02-2026-12-03)) and were not repeated.

| Gap | Searched (URL, time UTC) | Finding | Disposition |
| --- | --- | --- | --- |
| AFIR-008 corrigendum | Cellar resource `.../celex/32023R1804R(01)` with `Accept-Language: eng` (16:13Z): HTTP 404 "does not hold a content datastream of the requested type"; Cellar SPARQL, expressions of the work (16:14Z) | The corrigendum exists **only in Czech** (3 manifestations, all `CES`: "Oprava nařízení ... (EU) 2023/1804 ... (Úř. věst. L 234, 22.9.2023)") | **Acquire** the SPARQL result and the Czech text as evidence (P04). If confirmed, the English text used by every EU row is not corrected: AFIR-008 corrigendum part closes without a value change |
| AFIR-008 citing acts | Cellar SPARQL titles of the 11 citing acts (16:12Z) | Titles: FuelEU Maritime 2023/1805, RED III 2023/2413, ReFuelEU Aviation 2023/2405, ITS 2023/2661, EPBD recast 2024/1275, HDV CO2 2024/1610, TEN-T 2024/1679, countervailing duties 2024/1866 and 2024/2754, cohesion mid-term review 2025/1914, RIS 2025/2482 | Screen in P03: acquire the four that can state a road-charging duty (2023/2413, 2023/2661, 2024/1275, 2024/1679); the other seven are excluded on their subject (maritime, aviation, vehicle CO2, trade defence, cohesion funds, inland waterways) |
| AFIR-003 | `.../celex/02023R1804-20230922` (16:13Z) | HTTP 404 again (third day) | Retry once in the P04 batch and record the status; no other path (the dates equal the original act's entry into force) |
| AFIR-IT-003 | Normattiva Open Data `POST .../ricerca/semplice` text `2023/1804` (16:13:05Z) and `AFIR` (16:13:12Z); `POST .../atto/dettaglio-atto` for D.Lgs. 5/2026 (`26G00018`), articles 1 and 99 | `2023/1804`: the same 5 decrees as on 10:44Z. `AFIR`: 0 acts. Article requests answer 200 per article and 404 after the last one, so whole acts can be archived article by article | **Acquire** every article of D.Lgs. 5/2026 and of the current D.Lgs. 199/2021, and article 1 with the preamble of D.Lgs. 187/2025, then screen offline for "2023/1804". D.Lgs. 10/2026 (VAT consolidated text) and 81/2025 (tax procedure) are **excluded on their subject**: a tax act states no charging deployment duty; the matching article is not located (bounded) |
| AFIR-IT-004 | `POST .../ricerca/aggiornati` 2021-12-11..2026-12-03 (16:13:41Z): HTTP 400 "periodo di esportazione superiore a 12 mesi"; 2025-12-04..2026-12-03: 200, 793 acts | The endpoint lists acts updated by Normattiva in a window of at most 12 months | **Acquire** five consecutive windows covering 2021-12-11 to 2026-12-03 and test whether D.Lgs. 257/2016 (`17G00005`) and the other v1 Italian acts appear. The Gazzetta cross-check stays blocked |
| AFIR-006 | Raw already in `raw/`: `eu_32019R1745.xhtml` Art. 8 and `eu_sparql_dates.csv` | Art. 7 "Commission Delegated Regulation (EU) 2018/674 is repealed." Art. 8: "It shall apply from 12 November 2021." with no exception; provider `end_of_validity` of 32018R0674 = 2021-11-11, the day before (same convention as the three AFIR Art. 25(1) repeals) | **Resolve** in P05 as a documented date resolution (`2021-11-12`, two independent official sources), exact-key entry in [corrections.json](corrections.json); not applied to the v1 row in SQL |
| AFIR-IT-002 / AFIR-IT-001 | Repository, read only: `../../charging-grants/raw/20261203T155143Z/001_4e199b3deedc.pdf` (GU SG n. 151 of 2016-06-30, SHA-256 `01a57eae…`), `pdftotext -raw` | The issue carries the DPCM 18 aprile 2016 **and the full text of the 2015 PNIRE update** ("Il presente documento rappresenta l'aggiornamento del Piano Nazionale Infrastrutturale per la ricarica ..."); for the DPCM 26 settembre 2014, charging-grants holds only the Gazzetta ELI page `20261202T151359Z/009_c7d52d85333e.html` (`14A09267`), not checked for the plan text | **Deferred: owner decision.** This dataset's S02 classifies the Gazzetta Ufficiale as blocked until its reuse terms are verified; charging-grants selected the same Gazzetta PDFs citing L. 633/1941 art. 5 (official acts). The two decisions disagree and only the owner can align them; no Gazzetta file is used here |
| AFIR-005, AFIR-IT-006 | — | By design (usage restrictions, no missing value) | No search |
| AFIR-007 | Repository | — | P07 (dataset `.gitignore`) |

## P03 — complementary review (2026-12-03)

Against RQ1-RQ4 of the [S01 requirements](../README.md#requirements-s01). The S01 scope (decided by the user) is AFIR, Directive 2014/94/EU, their delegated/implementing acts and national implementation; a new act family is a scope change.

| Candidate | Relevance | Decision |
| --- | --- | --- |
| Corrigendum `32023R1804R(01)` | Could correct a certified EU value | **Include** (gap AFIR-008) |
| RED III 2023/2413, ITS 2023/2661, TEN-T 2024/1679 | May restate or reference AFIR duties; RED III has recharging-point provisions (smart and bidirectional charging) | **Acquire and screen**: a provision enters only if it states a road-vehicle charging deployment duty with a value or date not already represented; otherwise excluded with a reason |
| EPBD recast 2024/1275 | Recharging points and pre-cabling in buildings: a charging deployment duty, but for buildings, a new act family (its predecessors 2010/31/EU and 2018/844 would be needed for history) | **Acquire, screen, defer: owner decision** on extending S01 to building charging obligations. Not normalized here |
| FuelEU Maritime, ReFuelEU Aviation, HDV CO2 2024/1610, countervailing duties 2024/1866 and 2024/2754, cohesion 2025/1914, RIS 2025/2482 | Cite AFIR for definitions or context; HDV CO2 belongs to [eu-co2-standards](../../eu-co2-standards/README.md) | **Exclude** on subject (no road-charging deployment duty) |
| Italian D.Lgs. 5/2026, 199/2021 (current), 187/2025 | Only Italian acts citing Regulation (EU) 2023/1804 | **Include** for screening (AFIR-IT-003) |
| D.Lgs. 199/2021 art. 45-bis (found in P05) | Smart-charging certification of non-public points from 1 January 2027; transposes RED III Art. 20a | **Defer: owner decision**, with RED III and EPBD |
| Italian D.Lgs. 10/2026, 81/2025 | Tax acts | **Exclude** on subject |
| PNIRE plan texts (Gazzetta Ufficiale) | Italian national plan targets, high value for RQ1/RQ2 | **Defer: owner decision** (P02, AFIR-IT-002) |
| Regional/municipal charging rules, other member states, proposal/announcement stages | Outside S01 or no official source assessed | **Exclude** (unchanged S01/S02 decisions) |
| ARERA tariff decisions, charging grants, charging-point counts | Belong to Electric Mobility and [charging-grants](../../charging-grants/README.md) | **Exclude** (redundant with other datasets) |

**Owner decisions requested (P03):** (1) whether S01 extends to building and smart-charging obligations (EPBD 2024/1275 Art. 14, RED III 2023/2413 Art. 20a, D.Lgs. 199/2021 art. 45-bis); (2) the Gazzetta Ufficiale reuse basis for the PNIRE texts (AFIR-IT-002). Both are recorded as AFIR-009 in the [register](../DISCREPANCIES.md); the originals of (1) are already archived in P04.

## P04 — acquisition (2026-12-03)

[acquire_gap_recovery.py](acquire_gap_recovery.py), generic client, 1 s between requests, no access control bypassed, no Gazzetta request. Snapshots are kept in `gap-recovery/raw/`, **not** in `../raw/`: the certified v1 scripts treat every folder and manifest in `../raw/` as v1 input, so a new folder there would break the v1 tests and the v1 bytes. Manifest columns: `snapshot_file, source_url, method, request_body, kind, retrieved_at_utc, http_status, sha256, bytes, content_type, status`; failed requests are rows without a file.

| Manifest | SHA-256 | Rows | Stored | Failed |
| --- | --- | ---: | ---: | ---: |
| [SNAPSHOT_MANIFEST_GR_20261203T161704Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T161704Z.csv) | `6a7b5676…` | 240 | 131 | 109: 2 consolidated texts HTTP 404 (AFIR-003, third retry), 1 update window HTTP 400, 106 sub-article probes HTTP 404 (end of the bis/ter series, expected) |
| [SNAPSHOT_MANIFEST_GR_20261203T162332Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T162332Z.csv) | `9f0fecc2…` | 2 | 1 | 1 (HTTP 400) |
| [SNAPSHOT_MANIFEST_GR_20261203T162355Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T162355Z.csv) | `f502a3a2…` | 4 | 3 | 1 (HTTP 400: "Numero di atti superiore al limite consentito di 7000") |

Content (135 files, 51,051,062 bytes): 4 SPARQL queries and results (AFIR relations, 83 rows; candidate titles; corrigendum expressions; consolidations, unchanged 6 rows), 4 EU texts in English (2023/2413, 2023/2661, 2024/1275, 2024/1679; the TEN-T rendition is 43.7 MB because it embeds the network maps), the Czech corrigendum, the Normattiva Open Data home and site bundle (licence text), 2 word searches, 7 update windows, 110 articles (D.Lgs. 5/2026: 51, D.Lgs. 199/2021 current: 58, D.Lgs. 187/2025: art. 1). The two extra update runs split a window that exceeded the API limits (12 months, then 7000 acts); one 30-day window (2025-04-11 to 2025-05-10) still exceeds 7000 acts and is **uncovered**.

An earlier run (`20261203T161615Z`) crashed on a file-name bug before writing its manifest; its 15 unmanifested files were moved out of the repository (not used anywhere) and the script now writes the manifest in a `finally` block.

## P05 — additive normalization and QA (2026-12-03)

`python -B gap-recovery/build_gap_recovery.py` (offline, deterministic; reads v1 rows and raw files read-only through the unchanged v1 module):

| Output | Content |
| --- | --- |
| [gr_events.csv](processed/gr_events.csv), [gr_obligations.csv](processed/gr_obligations.csv), [gr_snapshots.csv](processed/gr_snapshots.csv) | Companion source `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY` (slug `afir-charging-mandates-gap-recovery`): 1 event, Regulation (EU) 2024/1679 (TEN-T; signed 2024-06-13, OJ 2024-06-28, in force 2024-07-18 computed from Art. 69 and equal to the Art. 68 repeal date; signature equal to the provider date); 4 obligation rows: Art. 38(1)(b) at least one HDV recharging station per freight terminal within 3 km by 2030-12-31 (2 metrics; best-efforts duty), Art. 41(1)(c) at least one bus/coach recharging station per multimodal passenger hub by 2030-12-31, Art. 10(2) redefinition of AFIR's core/comprehensive network references (no number); 1 snapshot |
| [gr_screening.csv](processed/gr_screening.csv) | 20 decisions: every legal act related to AFIR by Cellar and every archived Italian article containing "2023/1804" (include 1, exclude 15, defer 3, search result 1) |
| [gr_update_check.csv](processed/gr_update_check.csv) | 11 v1 Italian acts x 8 covered windows, plus the uncovered window: D.Lgs. 257/2016 is **not listed** in any covered window (2021-12-11 to 2026-12-03 except 2025-04-11..2025-05-10); no v1 Italian act was modified on Normattiva after the v1 retrieval of 2026-12-01 |
| [gr_date_resolutions.csv](processed/gr_date_resolutions.csv), [corrections.json](corrections.json) | AFIR-006: repeal of Reg. 2018/674 applies from 2021-11-12 (Reg. 2019/1745 Art. 8 "It shall apply from 12 November 2021."; Cellar end of validity 2021-11-11). One exact-key entry; **not applied** to the v1 row in SQL |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | Additive loader generated with the v1 `insert_check` pattern (idempotent, every column reconciled with binary collation, THROW on mismatch, exact counts) |

Reused: `wds.policy_events` (049), `wds.charging_obligations` (055), source ID pattern of the worked examples; **no new DDL** (the reserved number 068 was not used; it was later assigned to ecobonus-bookings, renumbered from 069). [test_gap_recovery.py](test_gap_recovery.py): 10/10 ([report](processed/S05_GAP_RECOVERY_QA_REPORT.json)): 19 v1 fingerprints unchanged and v1 corrections empty, raw hashes and no unlisted file, expected failures only, deterministic rebuild, mutation detected, quotes/values/deadlines in the snapshot text, unique keys and no collision with v1, event date order, exact-key correction against the v1 row, every related act screened, update-window coverage. The 16 v1 tests and `acquire_afir_charging_mandates.py verify` still pass.

## P06 — cumulative real SQL gate (2026-12-03)

[run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) runs in a throwaway SQL Server 2022 container (RTM-CU28, 16.0.4325.4). It has no published port, uses a random password that is never written, and the container is removed on exit. Result: exit 0, [log](processed/P06_SQL_RUN.log).

1. Migrations 001, 048-051, 053 and 055 run twice, with the ev-incentives, environmental-regulations and v1 loaders. The v1 S08 passes 26/26 before the additive rows.
2. The additive loader runs twice: 1 event and 4 obligations; the second pass changes nothing.
3. [validate_gap_recovery.sql](validate_gap_recovery.sql) passes 16/16. It checks counts (the other sources are unchanged: 81 events and 91 obligations in total), lineage to snapshot `2ab32d2c…`, joins to the setting event, separate dates, original units, the best-efforts flag, that AFIR (2023-09-22) is known before TEN-T (2024-06-28), no key collision with v1, AFIR-006 not applied to the v1 row, publication safety and trusted constraints.
4. The v1 loader is rerun with the additive rows present: no change.
5. The unfiltered v1 S08 fails, as expected, only on `no_obligation_attached_to_another_source` (AFIR-010). The [source-filtered copy](validate_afir_charging_mandates_s08_source_filtered.sql), which differs only in that check, passes 26/26.
6. Negative checks: an altered additive target makes the loader throw and roll back (4 rows remain); a dangling setting event is rejected by the foreign key.

## P07 — certification and publication (2026-12-03)

- Additive S09 `afir-charging-mandates-GR1`: [CERTIFICATION_GAP_RECOVERY.md](CERTIFICATION_GAP_RECOVERY.md), with 22 fingerprints.
- Regression re-run for P07: 10/10 additive tests, 16/16 v1 tests, `acquire_afir_charging_mandates.py verify` IDENTICAL.
- AFIR-007: the dataset [.gitignore](../.gitignore) un-ignores both SQL logs. [.gitattributes](../.gitattributes) pins `gap-recovery/processed/**` and `gap-recovery/*.json` as `-text`, because `core.autocrlf` would otherwise rewrite them on checkout.
- Registry: the companion source is added to [source_catalog.csv](../../../database/source_catalog.csv); [ER.md](../../../database/ER.md) and the [database README](../../../database/README.md) are updated. No new DDL.
- **Dataset marked post-S09 reviewed.** Remaining limits: AFIR-003, -005, -IT-001 to -IT-004, -IT-006, -009 (two owner decisions) and -010.
- Not committed or pushed: that is an owner gate.
