# Category 5 post-S09 recovery (events-and-news)

[Category](../README.md) · [Protocol P01-P07](../../POST_S09_RECOVERY.md) · [Phase contract](../../README.md#post-s09-category-gate) · [Database build/restore](../../database/BUILD_RESTORE.md)

Started 2026-12-05 after the owner's approval ("sono finiti i dataset di questa categoria? Se sì parti con lo step post-S09"). Every certified dataset of the category has scoped S09; `gdelt-news` is closed. This workspace is not a sixth dataset. Nothing certified is changed.

## Status per dataset

| Dataset | S09 version | P01 | P02 | P03 | P04 | P05 | P06 | P07 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [policy-timeline](../policy-timeline/gap-recovery/README.md) | `policy-timeline-S09-v1` | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 (loaded, ALL CHECKS PASSED) | done: [+57 events / 88 rates](../policy-timeline/gap-recovery/CERTIFICATION_POST_S09.md) |
| [eu-sanctions](../eu-sanctions/gap-recovery/README.md) | `eu-sanctions-S09-v1` | done 2026-12-05 | done 2026-12-05 (EUS-G4 not requested, D24; EUS-002 open) | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 (076, ALL CHECKS PASSED) | done: [+7 by-reference rows](../eu-sanctions/gap-recovery/CERTIFICATION_POST_S09.md) |
| [official-press](../official-press/gap-recovery/README.md) | `official-press-S09-v1` | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 | done 2026-12-05 (asset upload declined, D24) | done 2026-12-05 | done 2026-12-05 (item not loaded; bounded regression PASS) | done: [no additions](../official-press/gap-recovery/CERTIFICATION_POST_S09.md) |
| [opec-decisions](../opec-decisions/gap-recovery/README.md) | `opec-decisions-S09-v1` | done 2026-12-05 | closed 2026-12-05: owner save **declined (D24)**, documented limits | done 2026-12-05 (OD-G4) | closed: declined (D24), no additions | documentation fix only | done 2026-12-05 (bounded regression PASS) | done: [no additions](../opec-decisions/gap-recovery/CERTIFICATION_POST_S09.md) |
| [gdelt-news](../gdelt-news/README.md) | none (closed after the S03 pilot) | disposition below | — | — | — | — | — | — |

**`gdelt-news` disposition.** Closed by owner decision [D13](../S03_GDELT_CLOSURE_DECISION_20261204.md) (2026-12-04): no full run, no S04-S09, not loaded and not used in analysis; its folder is evidence for the decision only. It gets no post-S09 recovery. The limitation is explicit: no media-coverage or tone series in this category; sanctions are covered by `eu-sanctions` and OPEC supply decisions by `opec-decisions`. Recovery restarts only with a new owner decision that reopens the dataset.

## P01 evidence

[p01_audit.py](p01_audit.py) (`python -I p01_audit.py selftest`, then `run`; offline, read only, deterministic: two runs byte-identical) writes `post_s09_audit.json` and `post_s09_targets.json` in each dataset's `gap-recovery/`. It checks every fingerprint row of the four certificates against the working tree and the Git blobs of commit `4c08645a` (178 rows, 0 mismatches) and computes counts, coverage, NULLs, duplicates and gaps from the certified exports. The datasets' own checks were rerun on 2026-12-05, all PASS, with `git status` unchanged afterwards: `acquire_policy_timeline.py verify`, `certify_policy_timeline.py`, `acquire_eu_sanctions.py verify`, `acquire_official_press.py verify`, `package_release_assets.py verify`, `certify_official_press.py selftest` and `certify`, `certify_opec_decisions.py verify`.

## Consolidated P02/P03 candidates

| Batch | Targets | Access | Owner needed |
| --- | --- | --- | --- |
| A. Normattiva run | PT-G1 (5 months: L. 244/2007 and L. 190/2014 beyond comma 100, L. 549/1995), PT-G3 (one original-version probe for 99 excluded events), PT-G7 (refresh) | Normattiva Open Data, automated, 1 s spacing, stop at the first refusal (D6/D7) | no |
| B. Cellar refresh | EUS-G1 (acts after 2026-12-04), EUS-G4 (legal notice, one plain retry) | EUR-Lex / Cellar, automated | only a browser save if EUS-G4 is challenged again |
| C. MIMIT refresh | OP-G2 (items after 2026-12-04), OP-G5 (8 attachment links, after review) | MIMIT, automated, CC-BY 3.0 | no |
| D. OPEC owner save | OD-G1 (pre-2002 OPEC-published decision files linked from opec.org), OD-G2 (33 meeting numbers), OD-G3 (releases after 2026-11-29), hits of OD-G4 | opec.org, **manual browser save by the owner only** (D2; HTTP 402 to automated clients; no script, mirror or web archive) | **yes: the single owner acquisition handoff of the category** |
| P03 offline | PT-G9 (pre-1996 excise series in Category 1), EUS-G6 (refined-product join), OD-G4 (371 titles), OP-G5 review | repository only | no |
| P05 derived | PT-G5 (57 URNs), EUS-G2 (7 acts), OP-G4 (221 citations) | stored files, no acquisition | no |

Batches A-C run without the owner; batch D is prepared after the OD-G4 title review so that OPEC needs one handoff. Access limits stay as recorded: the Council site (HTTP 403) is not used; Gazzetta Ufficiale and ADM are not used (D6); opec.org only by the owner.

**Known limits, not P02 targets:** PT-G2 (3 decree-set months, D6), PT-G4 (2022 extension decrees and other decree texts), PT-G6, EUS-G3, EUS-G5, OP-G3 (30 first text versions), OP-G7, OD-G6, OD-G7, OD-G8 (OPEC bytes local only, D19: B01 blocker for this source).

**Owner decisions that would change scope (not assumed):** reopen D3 for pre-2022-10-22 MISE releases (OP-G1, covers the 2022 excise-cut announcements); reopen D6 (PT-G2, PT-G4); reopen D22 item 2 (OD-G5, 72 cells); reopen D13 (`gdelt-news`).

## Disagreements found (reported, not changed)

- `opec-decisions/CERTIFICATION.md` and OD-005 count 376 releases known by title only; after the 5-release complement (OD-011) the listing file gives 371 not stored. Documentation only; no data change.
- The [category README](../README.md) `opec-decisions` row still says "not Analysis Ready until the owner's review" although the certificate records the owner's approval on 2026-12-05.

- Fixed in this step (table structure only): the category README `official-press` row lacked the cell separator between Grain and Status.

Database sync check (P01): no changes required (no new data, table, view, source ID or migration in P01).

## P02-P05 results (2026-12-05)

Run on the owner's approval of 2026-12-05 ("avviali così, e fai tutti i passi senza chiedermi l'autorizzazione"). Details, snapshots and hashes are in each dataset's `gap-recovery/README.md`; this is the summary. No certified row, `raw/` file, `processed/` export or `corrections.json` changed; no SQL was run; no migration was added (latest remains 075).

| Dataset | New snapshots (all `verify` PASS) | Additive rows (not loaded) | Derived / review | Exclusions and open items |
| --- | --- | --- | --- | --- |
| policy-timeline | 4 Normattiva folders, 519 manifest rows (502 ok, 17 rejected locally and refetched) | 94 events (57 pass PT-017), 144 rate phrases, companion ID `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY` | PT-011: 57 act-page URLs and ELI issuers; PT-G7: 0 new acts; PT-G9: no series | DL 145/2013 gives no event; MASE 2008-03, 2008-05, 2014-03 still unexplained; Allegato I served in current version only |
| eu-sanctions | 1 Cellar folder, 29 rows (28 ok, legal notice challenged) | 7 provision rows (`by_reference_v1`, v1 source ID because they attach to v1 events) | EUS-G1: 0 new acts; EUS-G6 join, 1,228 rows | EUS-G4 to the owner |
| official-press | 1 MIMIT folder, 5 rows; release asset packed, not uploaded | 1 item, 1 relevance row (`not_relevant`), companion ID `EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY` | OP-G4: 0 candidates among 222 citations | OP-G5: 13 attachment links excluded |
| opec-decisions | none (no script contacts opec.org) | none yet | OD-G4: 13 candidates, 12 review of 371 titles; 371/376 documentation fix | OD-G1, OD-G2, OD-G3 and the 25 hits wait for the owner |

**Owner handoff:** [OWNER_HANDOFF_20261205.md](OWNER_HANDOFF_20261205.md): OPEC manual browser save (25 releases, 35 search tasks), one EUR-Lex legal-notice browser save, optional upload of the official-press release asset. **Outcome, D24 ([POST_S09_DECISIONS_20261205.md](POST_S09_DECISIONS_20261205.md), 2026-12-05):** OPEC save declined (OD-G1 to OD-G4 documented limits), official-press asset upload declined (`status: declined`), EUR-Lex notice not requested (EUS-002 open).

**Regressions (2026-12-05, after all P02-P05 work):** `acquire_policy_timeline.py verify`, `certify_policy_timeline.py` (`s09_certified_rows.csv` byte-identical), `acquire_eu_sanctions.py verify`, `normalize_eu_sanctions.py` (exports byte-identical), `acquire_official_press.py verify` and `selftest`, `package_release_assets.py verify`, `certify_official_press.py selftest` and `certify` (byte-identical), `certify_opec_decisions.py verify`, `p01_audit.py selftest` and every new `selftest`: all PASS; `git status` shows no change in any v1 `raw/` or `processed/` folder.

**Database sync check (P05):** two companion source IDs registered in [source_catalog.csv](../../database/source_catalog.csv) (60 entries); [ER.md](../../database/ER.md) and [database README](../../database/README.md) note the not-yet-loaded additions. No DDL, no loader: both are P06.

**Disagreements found (reported, not changed):** [01-data-collection/README.md](../../README.md) still counts 58 registry entries (15 companion IDs); it is outside the Category 5 write scope.

## P06-P07 results (2026-12-05)

Shared tools: [run_p06_sql.sh](run_p06_sql.sh) (additive SQL gate for policy-timeline and eu-sanctions: disposable SQL Server 2022 container from the local image, no published port, password only from `MSSQL_SA_PASSWORD`), [p06_compare.py](p06_compare.py) (exact readback, MASE and EUS-G6 join recomputation; `selftest` PASS), [certify_post_s09.py](certify_post_s09.py) (certified-row list, certificate fingerprints, dispositions; `selftest` PASS), [post_s09_dispositions.json](post_s09_dispositions.json) (final disposition of every P01 target: `dispositions` PASS, 31 targets). Results per dataset are in the table above and in each certificate; new migrations 076 (by-reference sanction provisions) and 077 (PT-018 view fix).

**Category close:** [CATEGORY_CLOSE_20261205.md](CATEGORY_CLOSE_20261205.md): **closed 2026-12-05**, B01-B06 PASS from GitHub ([B01 log](CATEGORY_CLOSE_B01_RUN.log), [SQL/backup/restore log](CATEGORY_CLOSE_RELEASE_SQL_RUN.log)); accepted limitation: opec-decisions originals local only (D19, D24).

**Disagreement reported (not changed):** the P01 files `post_s09_targets.json` are frozen P01 evidence (fingerprinted by the certificates); final dispositions are recorded in `post_s09_dispositions.json` instead of editing them.

Database sync check (P06/P07): `database/schema/076_…`, `077_…`, `schema/.gitattributes`, `ER.md`, `README.md` and `source_catalog.csv` (eu-sanctions SQL target) updated in this step.
