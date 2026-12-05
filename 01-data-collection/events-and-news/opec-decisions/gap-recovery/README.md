# opec-decisions post-S09 recovery (P01-P05, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Discrepancies](../DISCREPANCIES.md) · [Protocol](../../../POST_S09_RECOVERY.md) · [Category recovery](../../gap-recovery/README.md)

Additive workspace for the post-S09 gates. Nothing certified in `opec-decisions-S09-v1` is changed. D19: no OPEC text is copied here; the audit reads only committed processed files and manifests, never `raw/`.

Source: OPEC. © OPEC (Organization of the Petroleum Exporting Countries).

## P01 — baseline and audit (completed 2026-12-05)

Produced by [../../gap-recovery/p01_audit.py](../../gap-recovery/p01_audit.py) (offline, deterministic, `selftest` PASS): [post_s09_audit.json](post_s09_audit.json) and [post_s09_targets.json](post_s09_targets.json).

**Baseline.** All 53 fingerprints of the certificate match: 51 committed files equal the working tree and the Git blobs of commit `4c08645a`; the 2 generated loaders equal their local copies. Regression on 2026-12-05: `certify_opec_decisions.py verify` **VERIFY PASS** (51 files; it runs `register_opec_snapshot.py verify`, 5,970 local files PASS).

| Table | Loaded | Certified |
| --- | ---: | ---: |
| `market_events` | 240 (2002-03-15 to 2026-11-29) | 240 |
| `market_event_decisions` | 142 | 142 (139 first publications, 3 repeats, OD-022) |
| `market_event_quantities` | 2,250 in 61 tables | 2,175 (75 excluded: OD-013 3, OD-018 72) |

**Audit findings.** No duplicate release keys, URLs, decision or cell keys, no physical duplicates. 132 of 297 months have no stored release (a count, not proof of no decision). Certified cells: 590 with no period rule (OD-021), 1,484 with inferred `tb/d` (OD-015), 9 printed zeros (adjustment/compensation cells, as printed). Meeting numbers: 33 appear nowhere in the snapshot, 11 are mentioned without a release. Conflicting vintages: one owner save per release. 371 listing releases are not stored; the certificate and OD-005 still say 376, the count before the 5-release complement (documentation only).

## Exact gaps

| ID | Gap | Count | Class | Owner download |
| --- | --- | ---: | --- | --- |
| OD-G1 | Decision documents before 2002-03-15 (first Conference meeting in the snapshot: no. 119); D18 O2 (b) admits OPEC-published files linked from opec.org, no search recorded | not measured | P02 search → **declined by the owner (D24), documented limit** | declined (D24) |
| OD-G2 | Meeting numbers nowhere in the snapshot: Conference 184, 185, 186, 188 and 29 JMMC numbers | 33 | P02 search → **declined by the owner (D24), documented limit** | declined (D24) |
| OD-G3 | Releases after 2026-11-29 | not measured (declined) | P02 search → **declined by the owner (D24), documented limit** | declined (D24) |
| OD-G4 | Listing releases known by title only | 371 | P03 review done (25 hits); owner save of the hits **declined (D24), documented limit** | declined (D24) |
| OD-G5 | Transcribed cells with no independent check | 72 | out of scope by D22 item 2 | — |
| OD-G6 | Inconsistent printed Iran 2016 row | 3 cells | known source limit (OD-013) | — |
| OD-G7 | Certified cells with no stated period (inferred units: 1,484) | 590 | known limit by design (D20, D23) | — |
| OD-G8 | Original bytes local only | 5,970 files | known source limit (D19), blocks B01 for this source | — |

**Proposed P02/P03 (P01 text):** first the offline OD-G4 title review, then one owner handoff (manual browser, opec.org only) for OD-G1, OD-G2, OD-G3 and any OD-G4 hits. No script contacts opec.org. Results below.

## P03-P05 — results (2026-12-05, owner-approved plan)

No script contacted opec.org (D2, D19); nothing in `raw/` was read for new text or written; no OPEC text beyond the committed titles and URLs is used. Nothing certified changed. No SQL, no migration.

**P03 review, OD-G4** — [od_g4_title_screen.py](od_g4_title_screen.py) (offline, `selftest` PASS) screens the 371 listing titles not stored with three keyword tiers (decision wording, supply/price-statement wording, non-decision wording such as speeches, workshops, anniversaries; a decision term inside a non-decision phrase is excluded). Output [od_g4_title_screen.csv](od_g4_title_screen.csv) (SHA-256 `c2611376d602607dc89f2d689239efdd5f5453eff3456232907d344f2ebb78dd`), one row per title with the matched wording: **13 candidate**, **12 review**, 346 excluded. Titles are a screening aid only; a hit becomes data only after the owner saves the release and the v1 S04-S06 rules read it. This is a keyword screen, not a human review: a non-decision title can still hide a decision.

**P04/P05, owner handoff (prepared, not performed)** — [make_post_s09_download_list.py](make_post_s09_download_list.py) writes:

- [../DOWNLOAD_LIST_20261205_POST_S09.csv](../DOWNLOAD_LIST_20261205_POST_S09.csv): the 25 OD-G4 hits (13 `ODG4_candidate`, 12 `ODG4_review`), with the v1 `save_as` pattern `pr_<yyyymmdd>_<url slug>.html`; SHA-256 `f03b1e3822ebdec76b63fd1d86e3d7f7a5da59becf4cf83517efedf7b6feae3c`.
- [OWNER_SEARCH_TASKS_20261205.csv](OWNER_SEARCH_TASKS_20261205.csv): 35 search tasks, one re-save of the 2026 listing (OD-G3), 33 meeting-number searches (OD-G2), one bounded pre-2002 search (OD-G1), each with a blank `owner_result` column; SHA-256 `cccee964158f8ae43bcee7d0a22d80f99852ed86c012da527d3cf168da49fec9`.

Instructions are in the category [OWNER_HANDOFF_20261205.md](../../gap-recovery/OWNER_HANDOFF_20261205.md). After the owner's save: `check_saved_files.py`, then `register_opec_snapshot.py` and the v1 S04-S06 rules on the new folder, as additive rows (P05) under a companion source ID; certified rows unchanged.

**P05 documentation fix (no data change)** — the certificate and OD-005 now say 371 releases known by title only (611 listed − 240 stored); 376 was the count before the OD-011 complement. See [../CERTIFICATION.md](../CERTIFICATION.md) and OD-005 in [../DISCREPANCIES.md](../DISCREPANCIES.md). Neither file is in the certificate's fingerprint table; `certify_opec_decisions.py verify` still PASS.

**Status (updated 2026-12-05, D24):** the owner declined the manual opec.org save ([POST_S09_DECISIONS_20261205.md](../../gap-recovery/POST_S09_DECISIONS_20261205.md), D24 item 1: "rifiuta i nuovi comunicati, penso che ne abbiamo abbastanza"). OD-G1, OD-G2, OD-G3 and the 25 OD-G4 hits stay documented limits under the materiality and stop rule; no gap is claimed filled. The download list and search tasks stay in the repository for a later reopening. OD-G5 to OD-G8 stay known limits. P02/P04 closed (declined), no additive rows, no companion source ID. P06/P07 below.

## P06-P07 — SQL gate and post-S09 certificate (2026-12-05)

**P06** — no additive rows, so P06 is the bounded final regression of the certified scope: v1 `run_sql_validation.sh s08` (full S07 proof + S08), [P06_SQL_RUN.log](P06_SQL_RUN.log), **ALL CHECKS PASSED** (SQL Server 2022 RTM-CU28, 76 migrations; round trip 3,224 rows; 14 negative checks; repeat load 0 inserts; 074/075 views equal to the CSV recount).

**P07** — [CERTIFICATION_POST_S09.md](CERTIFICATION_POST_S09.md): `opec-decisions-S09-v1`, post-S09 reviewed, no additions (D24); `certify_post_s09.py verify opec-decisions` PASS. OD-G8 (bytes local only, D19) still blocks GitHub-first retrieval for this source.
