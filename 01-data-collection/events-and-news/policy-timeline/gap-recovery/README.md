# policy-timeline post-S09 recovery (P01-P05, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Discrepancies](../DISCREPANCIES.md) · [Protocol](../../../POST_S09_RECOVERY.md) · [Category recovery](../../gap-recovery/README.md)

Additive workspace for the post-S09 gates. Nothing certified in `policy-timeline-S09-v1` is changed; `raw/` is not read or written. This folder is not a dataset of its own.

## P01 — baseline and audit (completed 2026-12-05)

Produced by [../../gap-recovery/p01_audit.py](../../gap-recovery/p01_audit.py) (offline, deterministic, `selftest` PASS): [post_s09_audit.json](post_s09_audit.json) and [post_s09_targets.json](post_s09_targets.json).

**Baseline.** All 36 fingerprints of the certificate equal the working tree and the Git blobs of commit `4c08645a`. Regression on 2026-12-05: `acquire_policy_timeline.py verify` **VERIFY PASS** (9 manifests); `certify_policy_timeline.py` rewrote `s09_certified_rows.csv` byte-identical (`2e1f92e5…9827`).

| Table | Loaded | Certified |
| --- | ---: | ---: |
| `policy_events` (this source) | 290 events, 174 acts | 191 events, 135 acts |
| `fuel_excise_rates` | 421 | 287 (268 printed in lire) |

**Audit findings.** Gazette dates 1971-05-12 to 2026-09-17 (certified to 2026-08-11). No duplicate keys, no physical duplicates, no event repeated across snapshots. `effective_date` NULL in 127 certified rows (PT-006, by design); portal-home `event_url` in 40 certified rows (PT-011). Conflicting vintages: re-acquired articles only (PT-003, PT-007, PT-013); the profile keeps the latest copy. The MASE monthly cross-check covers 1996-02 to 2026-10: 16 change months explained, 6 averaging tails, 8 likely missing acts.

## Exact gaps

| ID | Gap | Count | Class | Owner download |
| --- | --- | ---: | --- | --- |
| PT-G1 | MASE change months with a Normattiva lead: 1996-02, 2008-03, 2008-05, 2014-03, 2015-01 (L. 244/2007 and L. 190/2014 stop at comma 100, PT-013) | 5 months | P02 search | no (Normattiva, automated) |
| PT-G2 | MASE change months with no lead, likely decree-set: 2011-07, 2011-11, 2012-08 | 3 months | known source limit (D6) | — |
| PT-G3 | Events excluded by PT-017 (served text later than entry into force), 13 of them 2022 or later (2022 excise cut, DL 5/2023) | 99 events, 134 rates | P02 search (one probe for an original-version request) | no |
| PT-G4 | 2022 extension decrees, DL 74/2012 ADM measure, Allegato I D.Lgs. 504/1995, MIMIT decree 31 March 2023 | not asserted | known source limit (D6, PT-001, PT-002) | — |
| PT-G5 | Ministerial-decree events with the portal home as URL | 57 (40 certified) | P05 derived (URN from stored JSON) | no |
| PT-G6 | Abrogation placeholders | 17 acts | known source limit (PT-008) | — |
| PT-G7 | Acts after the last snapshot (2026-12-04) | to be measured | P02 search (refresh, bundled with PT-G1/G3) | no |
| PT-G8 | 1970-01-01 to the first in-scope act (1971-05-12) | 0 found | no gap evidence | — |
| PT-G9 | Excise changes before 1996 without an independent series | 25 years | P03 review (Category 1, read only) | no |

**Proposed P02/P03 (P01 text):** one automated Normattiva run (PT-G1, PT-G3 probe, PT-G7 refresh; stop at the first refusal; D6/D7 unchanged) and the PT-G9 repository check. No owner download is needed. Results below.

## P02-P05 — results (2026-12-05, owner-approved plan, no owner input needed)

Nothing certified changed: new snapshots are in `gap-recovery/raw/`, which the v1 scripts never read (the v1 acquire module is imported with its `RAW` pointed here). No SQL was run; no migration was added. Normattiva only (D6/D7 unchanged: no Gazzetta Ufficiale, no ADM); user agent `research-data-collector`, 1 s spacing, no refusal met.

**P02 acquisition** — [acquire_post_s09.py](acquire_post_s09.py); `verify` **PASS** on all four manifests (every stored file re-hashed).

| Snapshot | Command | Manifest rows | Content |
| --- | --- | ---: | --- |
| `raw/20261205T120637Z/` | `acts` | 271 ok | terms page; the 4 v1 title searches (33 pages); exact `ricerca/avanzata` lookup of DL 145/2013 (`13G00189`, GU 2013-12-23); website act page (`caricaDettaglioAtto`) of the 235 v1 acts and of DL 145/2013 |
| `raw/20261205T153323Z/` | `articles` | 208: 191 ok, 17 failed | website article pages: the PT-G3 probe, then version 1 of the 99 PT-017 articles, every segment of split articles, every article of DL 145/2013, the D.Lgs. 504/1995 annexes and their update notes; each act page opened again in the same session (`it_web_act_session`, 50 pages). The 17 failures are URLs with a space (GU date printed with a time); Python refused them locally, nothing was sent |
| `raw/20261205T153855Z/` | `articles_retry` | 34 ok | the same 17 URLs with the space sent as `%20`, as in the site's own links, plus their session pages; 17 turned out byte-identical to copies already stored under the other link form (deduplicated by the builder) |
| `raw/20261205T154148Z/` | `segments_v1` | 6 ok | version 1 of the 3 new in-scope segments (3 session pages + 3 articles) |

Two earlier `articles` attempts (folders `20261205T151935Z`, `20261205T152504Z`) were made without the session cookie and Referer that the Category 2 Normattiva acquisitions use; they stalled, stored no file and wrote no manifest, were stopped, and the empty folders were removed. No refusal or challenge page was received.

**Results per gap**

| Gap | Result |
| --- | --- |
| PT-G7 | 0 new title-candidate acts in the 4 searches (GU ≥ 1970, v1 title terms) as of 2026-12-05T12:06Z |
| PT-G3 | The probe proved that the site serves version 1 (`art.versione=1`, DL 21/2022 art. 1, in force from 2022-03-22). All 99 PT-017 articles read in version 1: 88 in scope (new events `…:v1`), 11 not in scope in their original wording. Of the 88, **54 pass** the v1 PT-017 test (39 acts; 10 of the 12 from 2022 on, including DL 21/2022 art. 1) and 34 fail it (version 1 started after entry into force, e.g. sub-articles added by the conversion law such as DL 21/2022 art. 1-bis, DL 5/2023 art. 1-bis) |
| PT-G1 / PT-013 | Every segment of the split articles read. L. 244/2007 art. 1 segments 2 and 3 and L. 190/2014 art. 1 segment 4 are in scope (Open Data served segment 1 only). Their current text is from 2026 (fails PT-017), so version 1 was also read: all three pass (in force 2008-01-01 and 2015-01-01). L. 549/1995 art. 3 (1996-02) passes in its original version (in PT-G3). DL 145/2013 (lead for 2014-03): 18 articles read, none in scope (17 without a fuel term, 1 without an excise term); entry into force 2013-12-24 (`day_following`), [gr_lead_act_checks.csv](gr_lead_act_checks.csv). No text read explains the MASE changes of 2008-03, 2008-05 or 2014-03; they stay open |
| PT-G5 / PT-011 | [gr_event_url_fix.csv](gr_event_url_fix.csv): the 57 v1 events with the portal home as URL get the act-page URL that served that act (HTTP 200, page title equal to the act title, asserted) and the issuer printed in its ELI metadata (`eli:passed_by`, e.g. `MINISTERO_FINANZE`). Normattiva prints no URN for these ministerial decrees, so none is invented |
| PT-G9 | No independent pre-1996 excise series in the repository (MASE monthly starts 1996-01; the EU Oil Bulletin from 2005 has no normalized excise; nothing in Categories 2 or 3). Stays a known limit |
| Allegato I (PT-G4 probe) | The site serves the annexes of D.Lgs. 504/1995 in their current version only (Allegato I in force from 2026-11-24, Tabella A from 2025-04-05) with update notes; no history of past versions, so no event: [gr_allegato_I_versions.csv](gr_allegato_I_versions.csv) |

**P05 additive rows** — [build_post_s09.py](build_post_s09.py) (offline, `selftest` PASS, two runs byte-identical). The D4 screen, event type, rate regex and URN rule are imported from the v1 normalizer, entry-into-force wording and Category 2 keys from the v1 validator, the PT-017 test copied from the v1 certifier. Rows use the companion source ID `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY` (Category 2 precedent), so no v1 event code or count changes; asserted: unique codes, no v1 code reused, every rate has its event.

| File | Rows | SHA-256 |
| --- | ---: | --- |
| [gr_policy_events.csv](gr_policy_events.csv) (049 columns) | 94 events, 47 acts, GU 1973-03-22 to 2026-09-17; **57 pass PT-017**, 37 fail | `bbb188b9592cbd70bd527fc9e475184d1afcb1a00307820f03c0247c3d17cead` |
| [gr_fuel_excise_rates.csv](gr_fuel_excise_rates.csv) (069 columns, as printed) | 144 (88 on passing events) | `7c388c1ba4a1a0088d47681a514be2622144e004b782ceca790453ad2d2de394` |
| [gr_article_screen.csv](gr_article_screen.csv) | 139 texts: decision, `new_event`, `pt017_test`, v1 decision | `b22abc61f49593d686d0120f6c75889a7cb371a3002cc749a285f1eca3971488` |
| [gr_lead_act_checks.csv](gr_lead_act_checks.csv) | 1 (DL 145/2013) | `245c054f9955220fc912c438ab850b0c4c5f9b7120289fce0b51eeea2b7a062b` |
| [gr_event_url_fix.csv](gr_event_url_fix.csv) | 57 | `5ccf790dbd612c994198c30901b1ba18ddecc1bb412182e45be93d69f4485f79` |
| [gr_allegato_I_versions.csv](gr_allegato_I_versions.csv) | 3 annex pages | `b50d316e19fd15a29fc8b0fdb95a1f116def065ea3b393fdfbb70973323cce09` |

The 37 events that fail PT-017 are kept, as in v1, so that P07 can list them; only passing rows are candidates for certification. Event dates: GU date as publication (forecasting joins use it), `effective_date` only from the v1 act check (or the lead act check), retrieval time in the manifests.

**Category 2 overlap.** One act of the new events is in Category 2: L. 190/2014 (2 events, `in_scope_category2_act`, the v1 rule keeps fuel-excise provisions of such acts; PT-015). 5 ministerial decrees have no URN and use the act-page URL. No new act outside v1 is added (DL 145/2013 gave no event).

**Not changed:** v1 `processed/`, `raw/`, `corrections.json`; no correction is applied (the original versions are additional texts, not corrections of the v1 rows).

## P06-P07 — SQL gate and post-S09 certificate (2026-12-05)

**P06** — [build_loader_post_s09.py](build_loader_post_s09.py) (`selftest` PASS; reuses the v1 S07 builder with the companion source ID) writes [load_post_s09_sqlserver.sql](load_post_s09_sqlserver.sql); checks in [validate_post_s09.sql](validate_post_s09.sql); runner [../../gap-recovery/run_p06_sql.sh](../../gap-recovery/run_p06_sql.sh) `policy-timeline`. Result in [P06_SQL_RUN.log](P06_SQL_RUN.log): **ALL CHECKS PASSED** (SQL Server 2022 RTM-CU28, 77 migrations; companion rows 144 snapshots / 94 events / 144 rates, second pass 0; 16/16 checks; exact readback; MASE join 740 rows by publication date; 6 negative checks; Category 2 and every other source unchanged).

Decisions taken in P06: **PT-011** — the 57 derived act-page URLs are not written into the certified v1 rows; [gr_event_url_fix.csv](gr_event_url_fix.csv) stays a lineage file whose evidence pages are registered snapshots of the companion source (checked). **Category 2 overlap** — only L. 190/2014 (PT-015), reported, nothing reloaded. **PT-018** — the 069 monthly view raised Msg 537 in the cumulative database; additive migration 077 fixes the act key with identical results.

**P07** — [CERTIFICATION_POST_S09.md](CERTIFICATION_POST_S09.md): `policy-timeline-S09-v1+post-s09-r1`, 57 events / 88 rates certified ([gr_s09_certified_rows.csv](gr_s09_certified_rows.csv), `certify_post_s09.py certify`), 37 / 56 excluded (PT-017); `certify_post_s09.py verify policy-timeline` PASS.
