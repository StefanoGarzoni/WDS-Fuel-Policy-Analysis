# OPEC production decisions and communications — S09 Certification

**Status: S09 · Analysis Ready, version `opec-decisions-S09-v1`, certified 2026-12-05; owner human review approved on 2026-12-05 (section [Human review](#human-review)).** The certificate applies only to the certified rows and with the restrictions defined below. It does not claim that OPEC published no decision before 2002-03-15, that every decision communication on opec.org was selected, that every loaded row is certified, or that the original files can be rebuilt from the repository.

Source ID `EVENTS_AND_NEWS__OPEC_DECISIONS`. Source: [opec.org press releases](https://www.opec.org/) (25 yearly listing pages 2002-2026, 240 decision-series releases, 18 linked PDFs and 40 page images), saved by hand in a browser by the project owner (D2 a), three local snapshot folders of 2026-12-04/05. Owner decisions: [D2](../S01_OPEC_DECISIONS_D2_20261204.md), [D18](../S01_OPEC_DECISIONS_O1_O7_20261204.md), [D19](../S02_OPEC_TERMS_DECISION_20261204.md), [D20](../S05_OPEC_DECISIONS_20261205.md), [D21, D22](../S06_OPEC_DECISIONS_20261205.md), [D23](../S08_OPEC_DECISIONS_20261205.md).

## Sources, storage and reuse terms

- **Terms (D19, OD-001).** The opec.org Terms and Conditions (saved locally, `raw/20261204T230000Z/Organization of the Petroleum Exporting Countries.html`, SHA-256 `298e3eab…aa158d9c1`) forbid, without written OPEC authorization, distribution to third parties including other members of the organization (6.ii), storage in a shared electronic archive or database (6.iii) and copying (8); point 9 allows occasional research use with attribution. The owner states that a written OPEC authorization for university projects exists; **the curator has not seen it and it is not in the repository (unverified owner statement).** This certificate is built to stay within point 9 on its own.
- **Storage.** All OPEC files (5,970 files in `raw/20261204T230000Z/`, `raw/20261205T090000Z/`, `raw/20261205T100043Z/`) are **on the owner's PC only** (`raw/*/` git-ignored; no GitHub Release asset, no upload). Git holds the three manifests ([fingerprints](#version-fingerprints)) with URL, kind, save time (UTC), saving method, saved by, SHA-256 and size of every file; SQL holds 296 of these hashes in `wds.source_snapshots` / `wds.market_event_snapshot_lineage` (`storage = owner_local_only (D19)`, CHECK constraint), never the bytes. This is an owner-approved exception to the Phase 01 archive rule for this dataset only.
- **Minimal facts.** No full release text is stored: headline, dates, place, meeting number, one decision clause of at most 240 characters, and production-table cells as printed. Every row and report carries "Source: OPEC. © OPEC (Organization of the Petroleum Exporting Countries)"; any use of these rows must keep it.
- **Not reproducible from the repository (OD-001).** A second person cannot obtain the certified inputs from Git or a Release: the bytes exist only on the owner's PC. The repository proves only that the processed rows derive from files with the manifest hashes; a later browser save of the same URL will usually differ in bytes (pages are saved "Web page, complete", OD-003).

## Certified scope

| Table / view | Certified | Loaded |
| --- | ---: | ---: |
| `wds.market_events` | 240 | 240 |
| `wds.market_event_decisions` | 142 (139 first publications; 3 repeats flagged, OD-022) | 142 |
| `wds.market_event_quantities` | 2,175 | 2,250 |
| `wds.source_snapshots` / `wds.market_event_snapshot_lineage` (this source) | provenance only | 296 / 296 |
| `wds.v_opec_decisions_monthly` (074) | 297 months, 2002-03..2026-11 (counts certifiable rows, first publications by D23 item 1) | — |
| `wds.v_opec_target_production_country_month_v2` / `_vs_eia_..._v2` (075, D23 item 2) | 796 target cells (732 `tb/d` + 64 `kbd`), 2021-11..2026-08 | — |
| `wds.v_opec_target_production_country_month` / `_vs_eia_...` (074, v1) | 732 target cells (`tb/d` only), kept unchanged | — |

- **Certified rows:** the rows with `certified = yes` in [processed/s09_certified_rows.csv](processed/s09_certified_rows.csv), written by [certify_opec_decisions.py](certify_opec_decisions.py) `run`. One row per loaded row of the three fact tables (2,632 rows), columns `table`, `release_key`, `row_key` (empty for releases; `decision_index`; `table_ref|row|col`), `source_snapshot_sha256` (release page, or the file a cell was read from), `certified`, `reason`, `restrictions`.
- **Releases:** 240, published 2002-03-15 to 2026-11-29 (Conference 90, ONOMM 52, JMMC 47, other 51); 109 with an `event_date` (`event_date_rule_v1`).
- **Decisions:** 142 decision clauses from 114 releases, 2002-06-26 to 2026-11-01 (rules v2: maintain 33, increase 26, reaffirmation 22, decrease 17, extension 16, adjustment 11, compensation 9, level 8); 90 with a quantity as printed.
- **Table cells:** 61 production tables; 2,175 certifiable cells; units as printed or inferred, nothing converted (certifiable: `tb/d` 1,859 of which 1,484 inferred, `kbd` 206, `b/d` 77, `t/b` 33).
- **Times:** `published_date` = listing card date (equal to the mail-share and URL dates for 240/240); `available_from_date` = `published_date` + 1 day, Europe/Rome (D21), **the only join time**; `event_date` only by `event_date_rule_v1`; `effective_from` and table periods as stated; retrieval time = manifest file time (UTC). They are never mixed.
- **History:** from the earliest release on the yearly listing pages (2002-03-15) to the save of 2026-12-04/05 (latest release 2026-11-29). No row is inferred before the first stored release (D18 O2 b); the 1970 floor is not reached by this source.

```sql
-- load processed/s09_certified_rows.csv into #certified first ([table] is a reserved word)
SELECT e.* FROM wds.market_events_known_at(@as_of) e
JOIN #certified c ON c.[table] = 'market_events' AND c.release_key = e.release_key AND c.certified = 'yes';
SELECT d.* FROM wds.market_event_decisions_known_at(@as_of) d
JOIN #certified c ON c.[table] = 'market_event_decisions' AND c.release_key = d.release_key
 AND c.row_key = CONVERT(varchar(10), d.decision_index) AND c.certified = 'yes';
SELECT q.* FROM wds.market_event_quantities_known_at(@as_of) q
JOIN #certified c ON c.[table] = 'market_event_quantities' AND c.release_key = q.release_key
 AND c.row_key = CONCAT(q.table_ref, '|', q.row, '|', q.col) AND c.certified = 'yes';
-- equivalent in SQL: certified decisions and cells are exactly the rows with certifiable = 1
```

## Excluded from certification (loaded and flagged)

| Excluded rows | Reason | Issue |
| --- | --- | --- |
| 3 cells, `458-30-nov-2016` (`opec-agreement.pdf`), row IR Iran | Row internally inconsistent as printed (3,975 + 90 ≠ 3,797); kept as printed, `certifiable = 0`, no correction (D20 item 6) | OD-013 |
| 72 cells of 6 transcribed tables (`557-03-april-2025`, `563-03-may-2025`, `566-31-may-2025`, `569-5-july-2025`, `583-30-november-2025`, `587-4-january-2026`) | Transcribed from images with no stated total, identity or cross-table check, and not in the owner's sample; restricted by D22 item 2 | OD-018 |

The excluded cells are counted (`table_cells_restricted`) in `v_opec_decisions_monthly` and never enter the target views. No release or decision row is excluded.

## Restrictions on certified rows (loaded, flagged, not corrected)

| Rows / columns | Restriction | Issue |
| --- | --- | --- |
| All rows | Original bytes local only, not reproducible from the repository; authorization statement unverified | OD-001, D19 |
| Coverage | Decision series selected by title rules from the 611 listing cards (371 non-selected releases known by title only; this line said 376, the count before the 5-release complement of OD-011: documentation fix of 2026-12-05, post-S09 P05, no data change); 33 meeting numbers (Conference 184, 185, 186, 188; 29 JMMC numbers) appear nowhere in the snapshot and are recorded as not covered; the listing pages hold no release before 2002. A month with no release means none in the snapshot, not that OPEC decided nothing | OD-005, OD-008, OD-011 |
| 142 decisions (`OD-020` in `restrictions`) | Rule-based extraction (`normalization_rules_v2`) accepted on the owner's review of a 30-row sample (30/30 OK), not on a review of every row; **recall not measured**; the curator's strict reading of 40 random rows was 33/40; 11 `adjustment` rows state no direction; per-country amounts after a decision are not rows; an effective month stated in the next sentence is left empty | OD-020 |
| 3 decisions (`OD-022 repeat_of …`) | Repeats by `repeat_rule_v1` (074), confirmed by D23 item 1: kept and visible, not counted as decisions; counts and features use `is_first_publication = 1`. The paraphrased repeat `307-06-jun-2020` #2 is not caught and stays counted; the 22 `reaffirmation` rows are counted under their own type | OD-022, D23 |
| 1,611 cells (`OD-006`) | Transcribed by the curator (an AI agent) from page images and the image-only 13th ONOMM PDF ([IMAGE_TRANSCRIPTIONS_20261205.csv](IMAGE_TRANSCRIPTIONS_20261205.csv)); checked by stated sums where printed and by the owner's 434-cell sample (all OK) | OD-006, OD-009, OD-018 |
| 1,484 cells (`OD-015`) | Unit not printed: `tb/d` inferred from the size of the figures (D20 item 4) | OD-015 |
| 592 cells (`OD-021`) | Header states no period (or a month without a year); period not inferred | OD-021 |
| Values and totals | Kept as printed; stated totals differ from the row sums by 1-3 tb/d in 24 tables (source rounding, D20 item 3); two irregular printed separators read as 24,500 and 23,000,000 | OD-014, OD-016 |
| `event_date` (109 releases) | Rule output (`event_date_rule_v1`), the meeting as stated in the intro; never a join time | OD-012 |
| PDF cells paired by order (92) | In 3 tables a swap of two rows inside one block would not be caught by sums | OD-010 |
| `kbd` cells in the v2 target views (64) | `kbd` read as another spelling of `tb/d` (D23 item 2), not a conversion; the facts keep `kbd` and the view shows `unit_as_printed` | OD-025, D23 |
| Cells outside the target views | 218 country target cells with no single stated month (153 `tb/d`, 65 `kbd`), 86 with a period range, 20 in `t/b`: not expanded and not converted (D23 item 3); monthly signed changes summed only within one printed unit, 7 directed decisions in other unit texts only counted (D23 item 4) | OD-021, OD-025, D23 |
| `v_opec_target_vs_eia_country_month(_v2)` | Descriptive comparison with EIA actual production (crude incl. lease condensate); EIA rows carry no release date, so not a forecasting feature. Scale outliers (KAZ, OMN, DZA, SSD above target; KWT, IRQ, SAU 2026 below; others) flagged, not explained | OD-024 |
| EIA partner rows in S08 | Loaded through an S08-only loader from the certified Category 1 files; the Category 1 byte-level replay is not portable across zlib versions | OD-023 |
| Owner-filled sample | Fixed 2026-12-05: `parse_opec_decisions.py run` keeps the owner's `owner_check` marks in `s04_image_transcription_sample.csv` (same cell key and value text); the certifier re-run is strictly byte-identical, sample included | OD-026 (resolved) |
| All rows | An OPEC release is OPEC's statement of a decision, not proof of compliance or actual production. D1-D8 of the S08 log are descriptive; no causal or forecasting result is claimed | S01, README S08 |

**Leakage rule.** Forecasting and event-study features use a release, its decisions and its cells only from `available_from_date` (the Europe/Rome day after `published_date`), through `wds.market_events_known_at(@as_of)`, `wds.market_event_decisions_known_at(@as_of)`, `wds.market_event_quantities_known_at(@as_of)`, `wds.opec_decisions_first_publication_known_at(@as_of)` and, for targets, `known_at_month_start` / `latest_known_at_month_start`. Never filter on `event_date`, `effective_from`, table periods or retrieval time. A row of `v_opec_decisions_monthly` is complete at the month's end. S08 proved the as-of equality at all 689 boundaries (month starts, publication dates and the days after) for v1 and v2.

## Not covered

- Releases before 2002-03-15 and after 2026-11-29 (a later release needs a new owner save, a new snapshot and a new version).
- Non-decision releases (371 listed by title only; 376 before the OD-011 complement, documentation fix 2026-12-05), MOMR, World Oil Outlook, Annual Statistical Bulletin, OPEC Bulletin (D18 O1, O5), other languages (O4), secondary archives (O2), media reports.
- The 33 meeting numbers that appear nowhere in the snapshot (OD-008).
- Full release texts (D19) and per-country amounts inside decision sentences (OD-020).
- A persistent database: every SQL proof ran in a disposable container that was removed; the B03 integrated load does not include this source.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S02 | [README S01](README.md#s01-requirements-2026-12-04), D2, D18, D19 (terms read, local-only storage) |
| S03 | 3 manifests, 5,970 files; `python -I register_opec_snapshot.py verify`: **VERIFY PASS: 5970 manifest rows** on 2026-12-05 before A, before and after each `certify` run (no script contacted opec.org; `raw/` never written) |
| S04-S06 | `certify_opec_decisions.py selftest`: selftests of `register_opec_snapshot.py`, `check_saved_files.py`, `parse_opec_decisions.py`, `validate_opec_decisions.py`, `normalize_opec_decisions.py`, `build_loader_opec_decisions.py`, `s08_opec_decisions.py` and of the certification rules: all **SELFTEST PASS**. `certify_opec_decisions.py run` twice: parse → validate → normalize re-run on the local snapshot (S05 HARD CHECKS and S06 C01-C15 inside the scripts, exit 0), **all processed/ files byte-identical** (the owner's sample: identical except the `owner_check` column, which the parser empties and the certifier restores, OD-026); both runs printed identical results and `s09_certified_rows.csv` is byte-identical |
| S07 | [S07 log](processed/S07_SQL_RUN.log) (S09 rerun 2026-12-05T11:42:43Z-11:43:59Z): fresh disposable SQL Server 2022 (RTM-CU28) 16.0.4325.4 container `opec-decisions-sqlcheck-<pid>` from the local image, no published port, removed on exit; password generated per run, passed by variable name only, 0 occurrences in the log; the user's container `mssql` not used. All **75 migrations** (001-075), 073 twice unchanged; loader `4dbecfb6…a2dc3` (rebuilt byte-identical) pass 1 inserts 296 / 296 / 240 / 142 / 2,250, pass 2 inserts 0; **14/14 S07 checks PASS**; other sources unchanged; full round trip of 3,224 rows; 14 negative checks; ALL CHECKS PASSED. Differences from the S07-stage log (`f7b51dc3…4e96`): only `applied 75 migrations` and the `module_definitions_outside_073` state row (82 modules, because 074 and 075 now exist; unchanged before and after the load) |
| S08 | [S08 log](processed/S08_SQL_RUN.log) (2026-12-05T11:39:30Z-11:42:35Z, after D23): fresh disposable container, same rules; full S07 proof with 75 migrations; certified partner loaders (Brent 9,132, MASE monthly 740, EIA 522 / 117,527; second passes 0); 074 (5 objects) and 075 (2 objects) applied a second time unchanged; **28/28 S08 checks PASS** (22 of S08 plus 6 for 075); both 074 views and the v2 view equal to the recount from the CSVs (297 months; 732 v1 cells; 796 v2 cells: `tb/d` 732, `kbd` 64; 780 with an EIA value; 480 latest known at month start); rows unchanged after S08 and after the negative checks; ALL CHECKS PASSED |
| S09 | Regression rerun above; discrepancy decisions OD-001 to OD-026 reviewed (none closed by a value correction; [corrections.json](corrections.json) empty); certified rows defined by OD-013/OD-018 (`certifiable = 0`) and OD-020 (owner sample review); D23 applied (075); OD-026 fixed; ER, database README, catalog and `.gitattributes` synchronized; **owner human review approved 2026-12-05** |

## Owner decisions

| Decision | Content |
| --- | --- |
| [D2](../S01_OPEC_DECISIONS_D2_20261204.md) | Manual browser download by the owner; no script contacts opec.org (HTTP 402 to automated clients) |
| [D18](../S01_OPEC_DECISIONS_O1_O7_20261204.md) | S01 scope O1-O7: decision series and listing pages, earliest document on the site, production tables in scope, English only, MOMR etc. out, saved-by name |
| [D19](../S02_OPEC_TERMS_DECISION_20261204.md) | Terms: OPEC files local only; Git/SQL hold references, hashes and minimal attributed facts (replaces O6 a) |
| [D20](../S05_OPEC_DECISIONS_20261205.md) | Complement of 5 releases, `event_date_rule_v1`, rounding as printed, inferred `tb/d`, image transcription with owner sample, OD-013 kept and excluded |
| [D21, D22](../S06_OPEC_DECISIONS_20261205.md) | `available_from_date` = publication + 1 day; decision rules v2 then owner review; OD-018 tables restricted; catalog status |
| [D23](../S08_OPEC_DECISIONS_20261205.md) | `repeat_rule_v1` confirmed, first publications only; `kbd` = `tb/d` notation (075); no range expansion; signed changes per printed unit |

## Reproduction

From `01-data-collection/events-and-news/opec-decisions/` (Git Bash, Python 3 with PyMuPDF, Docker for the SQL steps). **Steps 1-2 need the owner's local `raw/` folders; they cannot run on a clone (OD-001).**

1. `python -I register_opec_snapshot.py verify` (all 5,970 files against the committed manifests).
2. `python -I certify_opec_decisions.py selftest`, then `python -I certify_opec_decisions.py run` (pipeline re-run, byte-identical check, loaders rebuilt against the SHA-256 in the logs, `s09_certified_rows.csv`, fingerprint table); `python -I certify_opec_decisions.py verify` (manifests plus every linked fingerprint below).
3. SQL proof: `MSSQL_SA_PASSWORD=<generated per run> ./run_sql_validation.sh s07 > processed/S07_SQL_RUN.log` and the same with `s08` (fresh disposable SQL Server 2022 container, no published port, removed on exit). The runner rebuilds both generated loaders and needs, read only, `../eu-sanctions/partner_s08_loader.sql` (`bbe7528a…e028`, checked) and the certified files of `fuel-market/opec-production`.

On a clone without `raw/`, only the fingerprints of the committed files, the S07/S08 SQL proof (it reads only processed files and manifests) and `certify_opec_decisions.py selftest` can be repeated.

## Review limits and conditions

- Parsing, transcription of the image tables, extraction rules, checks and this certificate were produced by an AI agent (the curator). The owner checked 434 transcribed cells (5 tables) and 30 decision rows; no person has read every release for this certificate.
- At certification the artifacts are not yet committed. The version is fixed by the fingerprints below; the commit that adds this file is the reproducible version of the committed part. The generated loaders are not in Git (`.gitignore`) and are rebuilt byte-identical.
- All fingerprinted files keep exact bytes in Git: `* -text` in [.gitattributes](.gitattributes) (this folder), `073`-`075` in `database/schema/.gitattributes`, and the six decision files in `events-and-news/.gitattributes`.
- Any change to the files below, a new owner save, or the receipt of the OPEC authorization text (D19 upgrade path) requires a new version and recertification.

## Human review

- Reviewer: Mattia Donghia (project owner)
- Date: 2026-12-05
- Result: **approved**, within the scope and restrictions above.
- Notes: approval given by the owner in the curator session ("fatto", then confirmed: section written by the curator from the owner's approval). The individual rows checked in this final review are not listed. Earlier owner reviews on record: image transcription sample 434/434 OK (`s04_image_transcription_sample.csv`, `b03ea9f7…6fed`) and decision sample v2 30/30 OK (`s06_decision_review_sample_v2.csv`, `23d35ad1…c45e7`).
- Suggested checklist:
  - a sample of certified releases: headline, publication date and URL against the saved page;
  - a sample of decision rows (type, quantity, effective date) against the release text, including the 3 repeats and `307-06-jun-2020` #2;
  - a sample of certified table cells, including some of the 64 `kbd` cells now in the v2 target view, against the saved table or image;
  - the 75 excluded cells (OD-013 row, the 6 OD-018 tables);
  - the restrictions above, in particular OD-001 (local-only bytes, unverified authorization) and the sample-based acceptance of decisions (OD-020, recall not measured);
  - decisions D2, D18-D23 as recorded;
  - the S07 and S08 logs (ALL CHECKS PASSED, no password in the logs).

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [raw/SNAPSHOT_MANIFEST_20261204T230000Z.csv](raw/SNAPSHOT_MANIFEST_20261204T230000Z.csv) | `f63458760ad6334b9315bc1f4893d10a41cbb2959c144a219aa585c3c0a0d62c` |
| [raw/SNAPSHOT_MANIFEST_20261205T090000Z.csv](raw/SNAPSHOT_MANIFEST_20261205T090000Z.csv) | `3e7e048a50de812e03f10bfee077a439f46a51d613ea6ecaffbc6f96aa528895` |
| [raw/SNAPSHOT_MANIFEST_20261205T100043Z.csv](raw/SNAPSHOT_MANIFEST_20261205T100043Z.csv) | `51536a08e64897d06d45bbd47ab2f049f2d995d3e567c8a7f2480baf8fcb6e8e` |
| [DOWNLOAD_LIST_20261204.csv](DOWNLOAD_LIST_20261204.csv) | `d71954d272eb57681b2ed028b2389b502af1f44af418f284d05f0fa64f450514` |
| [DOWNLOAD_LIST_20261205_COMPLEMENT.csv](DOWNLOAD_LIST_20261205_COMPLEMENT.csv) | `58637bb394911484a39e2c4f47281b6ad95b02732d3a2f31cb65fc4578839a52` |
| [IMAGE_TRANSCRIPTIONS_20261205.csv](IMAGE_TRANSCRIPTIONS_20261205.csv) | `2dc5ec6f11288fbdf5b0e9afd7d963eb12e78df4d337f02ed77672cf3f3a9300` |
| [normalization_rules_v1.json](normalization_rules_v1.json) | `d5bfe66ef3695e6895cb188c5220350fb18ce644072e1ab0b3e18983c602ef2f` |
| [normalization_rules_v2.json](normalization_rules_v2.json) | `aa7636babad6e4b68aa15ccbe8fad3dc1a8a3efde76bfc1401b8530873d2dad9` |
| [corrections.json](corrections.json) | `a247ac67e54011dfc8bd7ba4f3fbf6df5342a1dfead19401121aa011d7516a17` |
| [make_download_page.py](make_download_page.py) | `7c175a8b71fb3410536890c45320102fe93d1f7eb7b5e95c5ceac00d0061fa09` |
| [check_saved_files.py](check_saved_files.py) | `7b36d70a171293731286df143352237b8fafc06605f811f04adb838ad417161c` |
| [register_opec_snapshot.py](register_opec_snapshot.py) | `2d461cc8535a65b188496f2790192020ad28fcd8d23e6f877e688b2b6eda56e1` |
| [parse_opec_decisions.py](parse_opec_decisions.py) | `9fd5fccb793033b80ce7f530fe5bfb4fae083fcc7d1edeac89369a2c87fe4f56` |
| [validate_opec_decisions.py](validate_opec_decisions.py) | `d2f490c8ca690b006d3facf8d8a371748e3db375cf5a04b202225a5af8d75f1e` |
| [normalize_opec_decisions.py](normalize_opec_decisions.py) | `bf8cd4225dbf71e6b90e6555d35e38a53d9fc3407a49cc5c93df7163ea375a9e` |
| [build_loader_opec_decisions.py](build_loader_opec_decisions.py) | `7e104f5cb9cb23819d73fd7145e2c09a120da2dd8ef93a521b5fc13d69a2a09b` |
| [s08_opec_decisions.py](s08_opec_decisions.py) | `8c9cdb818036603400a867ed5c40077c17b6ac699b3665e33d6c79725b2d2486` |
| [certify_opec_decisions.py](certify_opec_decisions.py) | `d98dc3ade048928c7270bd4a1bc63a4975b11c15e55b6a2d4c9b3aa52f5481ca` |
| [run_sql_validation.sh](run_sql_validation.sh) | `382cb0fe0be43f740342230ba70a75263e2ad81a2f0abda24acc929b6cadd92d` |
| [validate_opec_decisions_s07.sql](validate_opec_decisions_s07.sql) | `df21dce6ddbb9f2ed2f47604a2fe5a59beef3f025fba5e160d2e6a641154cbdf` |
| [validate_opec_decisions_s08.sql](validate_opec_decisions_s08.sql) | `3247472f5581656515c11427a4c4c753bc6710f1c0b9b4f9b44d8aae7ea0aa3f` |
| [../../database/schema/073_market_events.sql](../../database/schema/073_market_events.sql) | `190960e13502baed7379616150011de268cc9f64eae9b390c7b26dd8dd2b617b` |
| [../../database/schema/074_opec_decisions_analysis_views.sql](../../database/schema/074_opec_decisions_analysis_views.sql) | `87227ae95bee202f7fd2d5621fd557dc9a47e608e7fd1d0341f190c563101dec` |
| [../../database/schema/075_opec_target_views_v2.sql](../../database/schema/075_opec_target_views_v2.sql) | `905aeeca040fe8fb6fae4ae8e87cabf845c11ed591d40a7343da8f61c494b20c` |
| [../S01_OPEC_DECISIONS_D2_20261204.md](../S01_OPEC_DECISIONS_D2_20261204.md) | `2daef9504d969fe8f63f27d16330a541529057e68c7bf45cbdde6df61fb64c3e` |
| [../S01_OPEC_DECISIONS_O1_O7_20261204.md](../S01_OPEC_DECISIONS_O1_O7_20261204.md) | `cf60d0a03a5728862b369be9628ef4aa4f647eea97876bd35e6ffe3c00340b5d` |
| [../S02_OPEC_TERMS_DECISION_20261204.md](../S02_OPEC_TERMS_DECISION_20261204.md) | `cc8ca2d829a2601d2c5e34fdbe3ec99fc9f7e09749a91632e214811c6d21ca44` |
| [../S05_OPEC_DECISIONS_20261205.md](../S05_OPEC_DECISIONS_20261205.md) | `6e86f4fbd080db7186a73fc160f526b4bfb75aa62a11162e19e1e2f013b53280` |
| [../S06_OPEC_DECISIONS_20261205.md](../S06_OPEC_DECISIONS_20261205.md) | `654fb8429ef1f2fb1d4d81899997eb128603c88e48bc41b94432490b99d9b604` |
| [../S08_OPEC_DECISIONS_20261205.md](../S08_OPEC_DECISIONS_20261205.md) | `d0308c352ef0c6070043519133c592e4fa5142e8761bf807d0ec3e381da0729c` |
| [processed/S07_SQL_RUN.log](processed/S07_SQL_RUN.log) | `1cbc4507b20fe95005308c7d32b97045d2c4033db987d444b514193808f47067` |
| [processed/S08_SQL_RUN.log](processed/S08_SQL_RUN.log) | `b37843c855bde788ed0cfcd9557b18c519e01d1238f8f17a628012b14eba2c72` |
| [processed/s04_image_transcription_sample.csv](processed/s04_image_transcription_sample.csv) | `b03ea9f712d13c897a13ebc63e20231747ef5eb7bb66fabb0920f96d62b86fed` |
| [processed/s04_listing_items.csv](processed/s04_listing_items.csv) | `78253f6ce1559889356df080f4939d8e9bcfe9f5b353901ef2500b43ba1295a7` |
| [processed/s04_profile.json](processed/s04_profile.json) | `fda0d50f3ed7749955debb3c9168cc8f0fda196f43f9761ac5c09ec1687a5cf7` |
| [processed/s04_releases.csv](processed/s04_releases.csv) | `deef2a2773a254cb570c98d835095ef7bfbc31df6ee7451c1fc834df94cf924a` |
| [processed/s04_sequence_gaps.csv](processed/s04_sequence_gaps.csv) | `abd6e3a954cf5f0012a9f09d98709a86fbf04ca78ef3d01666a5fe7101d5a64f` |
| [processed/s04_table_cells.csv](processed/s04_table_cells.csv) | `baa89fba54791ab653e1c62e46d7b0ae66610e55c7f4ceb6c075c824fa0d61b7` |
| [processed/s04_tables.csv](processed/s04_tables.csv) | `4e5f5f65603eca57ac8b1b06401bee9a324dcbdfcadb952ac354643068d26cc5` |
| [processed/s05_date_checks.csv](processed/s05_date_checks.csv) | `110e00fd1838a00dfd840b9479ab418ddf56b173c1b6d186bd2a8da84ce2b8d6` |
| [processed/s05_quality_report.json](processed/s05_quality_report.json) | `d922e34a89d9eeb5df9664319f0a0679254a4ff75a16eb5dcaee26f9f4e0beb3` |
| [processed/s05_sequence_gap_review.csv](processed/s05_sequence_gap_review.csv) | `d241d6cc842aa5be530fbb611f4d7a0eedf983c8a478410d7143a1a79ed5d320` |
| [processed/s05_table_checks.csv](processed/s05_table_checks.csv) | `b9baf073f7690eeaaf4835387aca09011f762b84c47747ac61ba62b06bd5aa78` |
| [processed/s05_table_rows.csv](processed/s05_table_rows.csv) | `571c2198262dedda56e0d272999530067767298421cfe7334e69233899a9102d` |
| [processed/s06_decision_review_sample.csv](processed/s06_decision_review_sample.csv) | `70a924cf2c87e5ee3f692805166856f09ec293c2498f3fc3be257808ccad708e` |
| [processed/s06_decision_review_sample_v2.csv](processed/s06_decision_review_sample_v2.csv) | `23d35ad1d5674262f04adfe5693962e5d90c6a292e127496c5d21d0b661c45e7` |
| [processed/s06_market_event_decisions.csv](processed/s06_market_event_decisions.csv) | `fe8f5a9b993f939780be496934e1c010701e1753fbe13247ff7375efcff28712` |
| [processed/s06_market_event_quantities.csv](processed/s06_market_event_quantities.csv) | `6167ff9c15df5c0ed7645460ad96c4390f198e74801e275657389ed66768112a` |
| [processed/s06_market_events.csv](processed/s06_market_events.csv) | `0ccb42b46a771f92e6221775f9792e20b7f366499120ba694b59639716bd137b` |
| [processed/s06_quality_report.json](processed/s06_quality_report.json) | `772322c82bddf14150f3d2ab5dfa667b937b54ee235e482ec676266c8cba653e` |
| [processed/s09_certified_rows.csv](processed/s09_certified_rows.csv) | `e4a127be54d1b56e277ab54a496afad3ef81888bee90a71c49ce3bf86af0b024` |
| `load_opec_decisions_sqlserver.sql` (generated, not in Git) | `4dbecfb6e67150f3485e8230e10e970428f21269d66a1aadfa322e10acda2dc3` |
| `eia_production_s08_loader.sql` (generated, not in Git) | `9120fdd3bce8793e11af1a7cc366e2001b6088077cbf9a5cadbe84dd9485a89a` |
