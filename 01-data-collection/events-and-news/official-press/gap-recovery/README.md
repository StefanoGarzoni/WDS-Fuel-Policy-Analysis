# official-press post-S09 recovery (P01-P05, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Discrepancies](../DISCREPANCIES.md) · [Protocol](../../../POST_S09_RECOVERY.md) · [Category recovery](../../gap-recovery/README.md)

Additive workspace for the post-S09 gates. Nothing certified in `official-press-S09-v1` is changed; `raw/` is not read or written. This folder is not a dataset of its own.

## P01 — baseline and audit (completed 2026-12-05)

Produced by [../../gap-recovery/p01_audit.py](../../gap-recovery/p01_audit.py) (offline, deterministic, `selftest` PASS): [post_s09_audit.json](post_s09_audit.json) and [post_s09_targets.json](post_s09_targets.json).

**Baseline.** All 49 fingerprints of the certificate match: 44 committed files equal the working tree and the Git blobs of commit `4c08645a`; the generated loader and the 4 Release assets equal their local copies. Regression on 2026-12-05: `acquire_official_press.py verify` and `package_release_assets.py verify` **VERIFY PASS**; `certify_official_press.py selftest` PASS and `certify` rewrote `s09_certified_rows.csv` byte-identical (`88fb9bd5…05f9`).

| Table | Loaded | Certified |
| --- | ---: | ---: |
| `news_events` | 1,799 | 1,769 (2022-10-22 to 2026-12-04; 672 with `event_date`) |
| `news_event_relevance` | 3,598 | 1,769 (v2: fuel 62, energy 38) |
| `news_event_act_links` | 7 | 3 |

**Audit findings.** No duplicate URLs, item IDs, bodies or physical rows; 2 title pairs are distinct recurring meetings (OP-008). Every month 2022-10 to 2026-12 has items; 11 of 51 months have no certified fuel/energy item (a count, not a gap). Conflicting vintages: none stored; 30 updated items exist only in their latest version (OP-007, excluded by D17). 221 act citations are unverified, 117 attachment links not downloaded (8 in certified fuel/energy items).

## Exact gaps

| ID | Gap | Count | Class | Owner download |
| --- | --- | ---: | --- | --- |
| OP-G1 | MISE releases before 2022-10-22, incl. the 2022 excise-cut announcements | not measured | out of scope by decision D3; reopening is an owner decision | — |
| OP-G2 | Items after the listing read of 2026-12-04T15:27Z | to be measured | P02 search (low priority refresh) | no (automated, CC-BY 3.0) |
| OP-G3 | First text version of updated items (5 relevant) | 30 items | known source limit (S01 forbids web archives) | — |
| OP-G4 | Unverified act citations | 221 | P05 derived (re-match, no acquisition) | no |
| OP-G5 | Attachments of certified fuel/energy items | 8 links | P03 review before any download | no |
| OP-G6 | Link to Category 2 `DD_20240612` never visible as-of | 1 link | out of scope (Category 2, D17) | — |
| OP-G7 | Character missing in one page | 1 | known source limit (OP-005) | — |

**Proposed P02/P03 (P01 text):** OP-G5 review and, if useful, one batch with the OP-G2 refresh; OP-G4 in P05. No owner download is needed. Results below.

## P02-P05 — results (2026-12-05, owner-approved plan, no owner input needed)

Nothing certified changed: the new snapshot is in `gap-recovery/raw/`, which the v1 scripts never read (the v1 acquire module is imported with its `RAW` pointed here). No SQL was run; no migration was added.

**P02 acquisition, OP-G2** — [acquire_post_s09.py](acquire_post_s09.py) `refresh` (same user agent and method as v1: robots, legal notice, listing pages until one holds a known item, then the new items; attachment links recorded, not downloaded), `verify` **PASS**. Snapshot `raw/20261205T120526Z/` (manifest `raw/SNAPSHOT_MANIFEST_20261205T120526Z.csv`, 5 rows: robots, terms, listing page 1, 1 item, 1 attachment link not downloaded). One new item: "5G, il Mimit aggiudica i lotti delle frequenze nella banda 26 GHz bassa", published 2026-12-04 (after the v1 listing read of 2026-12-04T15:27Z), SHA-256 `761b4af195939baef0a75794f54ba318992f7280b3a0e471c4ee11e5194423f7`; relevance v2: `not_relevant`.

**Raw storage (D14)** — [package_post_s09.py](package_post_s09.py) packs the folder with the v1 packer unchanged (paths and tag only): `official-press_raw_20261205T120526Z.tar.gz`, 4 files, 72,405 bytes, SHA-256 `f35b24d0395d067fe3c28c8485d58af6b16c8c348a91ed8a52b57466a86ba064`, tag `official-press-raw-post-s09-20261205`, `verify` PASS and two packings byte-identical. **Upload declined by the owner (D24, [POST_S09_DECISIONS_20261205.md](../../gap-recovery/POST_S09_DECISIONS_20261205.md), 2026-12-05):** the entry in [github_release_assets.json](github_release_assets.json) now has `status: declined` (`status_decision: D24`; `pack` writes it, the archive bytes are unchanged); the snapshot stays local and git-ignored and its row stays out of certified scope. `raw/*/` and `release_assets/` are git-ignored ([.gitignore](.gitignore)).

**P03 review, OP-G5** — the 8 certified fuel/energy items carry 13 attachment links: the MIMIT quarterly report and dashboard (2023-10), the DM of 29 November 2023 on the social card, RC auto / IVASS, the Italy-Canada critical-minerals text, `CAR_carburanti_1.pdf` (2025-06), the BMTI / Istat note (2026-08), the Italy-Germany declaration. None is downloaded: the price figures are already in Category 1 (MIMIT and ISTAT series), the rest is outside the D4 fuel-excise scope or not about fuel. Exclusion, not a gap.

**P05 derived** — [build_post_s09.py](build_post_s09.py) (`selftest` PASS; v1 `parse_item`, relevance rules v2 (D15), event-date rule v1, `available_from` = published + 1 day). New rows use the companion source ID `EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY`, so the v1 counts and checks do not change.

| File | Rows | SHA-256 |
| --- | ---: | --- |
| [gr_news_events.csv](gr_news_events.csv) | 1 | `1c3fce97f4c4f13ca9627d2d5ac88188d25181262ce52fce5776ebcab47ef494` |
| [gr_news_event_relevance.csv](gr_news_event_relevance.csv) | 1 (v2, `not_relevant`) | `020f1158f6b3ff65513b995b3dd4c897837d473ce9bec78f00792ac199eceb82` |
| [gr_source_snapshots.csv](gr_source_snapshots.csv) | 2 | `6aabd4063fafe85cfd5e25bf6a1c19a2faa41194a90151d60f3e81ef1f64676b` |
| [gr_act_link_rematch.csv](gr_act_link_rematch.csv) | 222 | `d7fde68eca09d6b7096959470f1e2f95fea519c2b0b6aa2571844c2749f24671` |

**OP-G4** — the 221 v1 `unverified` citations and the 1 citation of the new item were matched again by act key against every event loaded now, including the 94 post-S09 policy-timeline events: **0 candidates**. The cited acts (e.g. DL 104/2023) are outside the loaded event sets; the citations stay unverified. No link is created.

**Exclusions:** OP-G5 attachments (above). OP-G1, OP-G3, OP-G6, OP-G7 stay as classified at P01.

## P06-P07 — SQL gate and post-S09 certificate (2026-12-05)

**P06 decision:** the one new item is **not loaded** — relevance `not_relevant`, no act link, and its raw snapshot stays local because the Release upload was declined (D24), so it could not meet the retrieval rule of the certified rows. P06 is therefore the bounded final regression of the certified scope: v1 `run_sql_validation.sh s08` (full S07 proof + S08), [P06_SQL_RUN.log](P06_SQL_RUN.log), **ALL CHECKS PASSED** (SQL Server 2022 RTM-CU28, 76 migrations; round trip 1,806 rows; 11 negative checks; repeat load 0 inserts).

**P07** — [CERTIFICATION_POST_S09.md](CERTIFICATION_POST_S09.md): `official-press-S09-v1`, post-S09 reviewed, no additions; `certify_post_s09.py verify official-press` PASS. `EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY` stays not loaded.
