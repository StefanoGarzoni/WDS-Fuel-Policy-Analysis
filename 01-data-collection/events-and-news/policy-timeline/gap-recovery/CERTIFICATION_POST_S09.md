# policy-timeline post-S09 certificate (P07, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Workspace](README.md) · [Discrepancies](../DISCREPANCIES.md) · [Category recovery](../../gap-recovery/README.md)

**Version `policy-timeline-S09-v1+post-s09-r1`.** Additive to `policy-timeline-S09-v1`, which is unchanged (its 36 fingerprints re-hashed equal on 2026-12-05). Companion source ID `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY` (slug `policy-timeline-gap-recovery`), Normattiva website, original article versions (`art.versione=1`) and the split-article segments Open Data did not serve (PT-017, PT-013). Reuses 049 and 069 without new DDL; one view fix, migration 077 (PT-018). Owner approval of the post-S09 plan and of this step: 2026-12-05 ("fai tutti i passi senza chiedermi l'autorizzazione"), decisions in [POST_S09_DECISIONS_20261205.md](../../gap-recovery/POST_S09_DECISIONS_20261205.md).

## Scope

| Object | Loaded (companion) | Certified post-S09 | Excluded |
| --- | ---: | ---: | ---: |
| `wds.policy_events` | 94 events, 47 acts | **57 events, 41 acts** (GU 1973-03-22 to 2026-09-17; 10 from 2022 on; 36 with an effective date) | 37 (version 1 started after entry into force: v1 PT-017 rule) |
| `wds.fuel_excise_rates` | 144 rate phrases | **88** (rates of certified events) | 56 |
| `wds.source_snapshots` | 144 (companion) | evidence only | — |

The certified rows are listed in [gr_s09_certified_rows.csv](gr_s09_certified_rows.csv) (`certify_post_s09.py certify`, deterministic); no database column marks them, as in v1. Rule: the v1 S09 rule, unchanged — an event is certified only when the served text version started no later than the act's entry into force, or within 15 days of Gazzetta publication where entry into force is unknown. Times: GU date = publication (the only time forecasting joins use), `effective_date` only with evidence (CK enforced), retrieval time in the manifests; units and wording as printed (lire kept).

The v1 events these versions replace for analysis stay loaded, excluded and unchanged (99 events, 134 rates of `policy-timeline-S09-v1`). A consumer wanting the certified union reads v1 `processed/s09_certified_rows.csv` (191 / 287) plus this file (57 / 88); `wds.policy_timeline_events_known_at` and the 069/077 view stay v1-only by design (checked: `v1_functions_and_views_still_v1_only`).

## Evidence

| Gate | Evidence | Result |
| --- | --- | --- |
| P01 | [post_s09_audit.json](post_s09_audit.json), [post_s09_targets.json](post_s09_targets.json) | baseline equal to commit `4c08645a` |
| P02-P05 | [README.md](README.md); 4 manifests, `acquire_post_s09.py verify` PASS; `build_post_s09.py selftest` PASS, two runs byte-identical | 94 events / 144 rates |
| P06 | [P06_SQL_RUN.log](P06_SQL_RUN.log), runner [../../gap-recovery/run_p06_sql.sh](../../gap-recovery/run_p06_sql.sh) `policy-timeline`, SQL Server 2022 RTM-CU28 16.0.4325.4, `SQL_Latin1_General_CP1_CI_AS`, disposable container from the local image, no published port | **ALL CHECKS PASSED** |

P06 detail: all 77 migrations on a fresh database; baseline = 16 Category 2 loaders, certified policy-timeline and eu-sanctions loaders (pinned SHA-256), Brent/MASE partner loader; the companion loader [load_post_s09_sqlserver.sql](load_post_s09_sqlserver.sql) inserted 144 / 94 / 144, a second pass 0; 16/16 checks of [validate_post_s09.sql](validate_post_s09.sql); exact readback of all 94 events and 144 rates, every column, against the CSVs ([../../gap-recovery/p06_compare.py](../../gap-recovery/p06_compare.py)); PT-011 lineage (57 v1 rows still carry the portal URL, 57 evidence pages registered); MASE monthly × v1 + post-S09 acts by publication date only, 740 rows equal to values computed from the CSVs, no act published on or after the month start counted; every other source's rows, checksums, views and validator results unchanged (one expected change, below); v1 loaders reload with 0 inserts before and after; negative tests: the loader THROWs and rolls back on a trailing space and on an altered rate, FK / CK effective / CK rate index / PK rejected; no change left.

**Category 2 overlap (reported, README rule).** Only L. 190/2014 (`IT:14G00203:*`, 2 events) is also an act of Category 2 `environmental-regulations` (PT-015): distinct article-level events under this source, no Category 2 row reloaded or altered (`gr_category2_overlap_is_l190_2014_only` PASS).

## Remaining limits

| Limit | Class | Reference |
| --- | --- | --- |
| 37 companion events / 56 rates excluded (version 1 newer than entry into force; e.g. articles added by conversion laws) | source limit, excluded and listed | PT-017 |
| v1 check `validate_policy_timeline_s07` `no_act_urn_shared_with_another_source` returns FAIL once the companion is loaded (it shares v1 URNs by design); replaced by the source-filtered `v1_no_act_urn_shared_except_with_gr_companion` (PASS). The v1 file is fingerprinted and not edited | documented validator effect | P06 log |
| 57 v1 ministerial-decree events keep the portal home URL; the act-page URLs stay a lineage file ([gr_event_url_fix.csv](gr_event_url_fix.csv)), not written into certified rows | documented limit | PT-011 |
| 069 monthly view could fail (Msg 537) in a cumulative database; fixed by additive migration 077, results identical | closed | PT-018 |
| MASE change months 2008-03, 2008-05, 2014-03 unexplained; 2011-07, 2011-11, 2012-08 decree-set; Allegato I history not served; pre-1996 independent series absent | source limits (D6) | README P02-P05 |
| Post-S09 work not yet committed or pushed; GitHub-first retrieval not possible until pushed | process | [CATEGORY_CLOSE_20261205.md](../../gap-recovery/CATEGORY_CLOSE_20261205.md) |

## Regression commands

1. `python -I gap-recovery/acquire_post_s09.py verify` (from the dataset folder) — every post-S09 snapshot re-hashed.
2. `python -I gap-recovery/build_post_s09.py selftest`; `python -I gap-recovery/build_loader_post_s09.py selftest`, then without argument (loader byte-identical to the fingerprint).
3. `python -I ../gap-recovery/certify_post_s09.py certify` (byte-identical list) and `verify policy-timeline`.
4. `MSSQL_SA_PASSWORD=<generated per run> ../gap-recovery/run_p06_sql.sh policy-timeline > gap-recovery/P06_SQL_RUN.log`.

## Version fingerprints

| File | SHA-256 |
| --- | --- |
| `gr_policy_events.csv` | `bbb188b9592cbd70bd527fc9e475184d1afcb1a00307820f03c0247c3d17cead` |
| `gr_fuel_excise_rates.csv` | `7c388c1ba4a1a0088d47681a514be2622144e004b782ceca790453ad2d2de394` |
| `gr_s09_certified_rows.csv` | `a9d33e083668ff57084f7b58b0a18f100f72d86b4b429092777ef43a62aca837` |
| `gr_article_screen.csv` | `b22abc61f49593d686d0120f6c75889a7cb371a3002cc749a285f1eca3971488` |
| `gr_event_url_fix.csv` | `5ccf790dbd612c994198c30901b1ba18ddecc1bb412182e45be93d69f4485f79` |
| `gr_lead_act_checks.csv` | `245c054f9955220fc912c438ab850b0c4c5f9b7120289fce0b51eeea2b7a062b` |
| `gr_allegato_I_versions.csv` | `b50d316e19fd15a29fc8b0fdb95a1f116def065ea3b393fdfbb70973323cce09` |
| `load_post_s09_sqlserver.sql` | `f70b0416d75f368f7eaef90ce29230ba81fb6af9a1072c4895659ed9260c4dff` |
| `validate_post_s09.sql` | `d68725625cf81212dc5952c8635e464b4e3f9f6316569c818a335af93cc1f97f` |
| `build_post_s09.py` | `e3be6c2395c28a7af32d04072603549f28ade63ba772f484e2fe9c0a48b1b85e` |
| `build_loader_post_s09.py` | `c716e64dd3c7b000e59f387d8923b44bceacf070d88e1bd47766d2ac230bf803` |
| `acquire_post_s09.py` | `f7a7cf0dc89014bfd45a11ee5e1bce52bcf41424930f9173b9f295289f070469` |
| `post_s09_audit.json` | `ac8cfe2aa7cb258d54df910a85558f9167ddca1070dab1fb8ea9779436597137` |
| `post_s09_targets.json` | `86273de17a236ad5162fe0404366c9c5c5cf20a7ed20d2ef1a725e660f185ce6` |
| `raw/SNAPSHOT_MANIFEST_20261205T120637Z.csv` | `523cd263da0d7ef990b3e9de66556db02796941686e233f2998a2cc3de7bd25b` |
| `raw/SNAPSHOT_MANIFEST_20261205T153323Z.csv` | `fdcbe8d8a1c8dcd2efe6a0c23f42c3b87bbc70507ac69851fe00c9085d01bb23` |
| `raw/SNAPSHOT_MANIFEST_20261205T153855Z.csv` | `95bc60bf325ae990243e9f93ae07fba32f2d209969a3c93d6bf88615e1c1b036` |
| `raw/SNAPSHOT_MANIFEST_20261205T154148Z.csv` | `a3bbb6554e793d31fc5b1dd55198425e1563b2febf893a85b9cafca5513d7f16` |
| `P06_SQL_RUN.log` | `a7daf1072bf3d75bea33f57f81c8161c6c8f540b9e910d22d089a6bf96d5c904` |
| `../../gap-recovery/run_p06_sql.sh` | `60ce1a16150a48ac5117f81530c71ddb32c9608cb5ad21ab248129b5ad2e090e` |
| `../../gap-recovery/p06_compare.py` | `21a6d938d5fc24e4138e91423de3eb707faf6123a7f63ac984b1313fc2bf198b` |
| `../../gap-recovery/certify_post_s09.py` | `6d5410a78ce4b9a7a579de9f8c4580bef14d8256cf30ee484578a23b7b03a6d7` |
| `../../../database/schema/069_fuel_excise_rates.sql` | `60cd440e73bc7745f594361c251186cf40e2f721dcecf8c7af980e1107aabc47` |
| `../../../database/schema/077_policy_timeline_monthly_view_act_key.sql` | `cb0cf860dc99279de4da8cf90e1876191fd786cf8d87e26518620470aebc5e20` |
| `../CERTIFICATION.md` | `855b1d718ec481c6a85a23ebdeb5c2a643d3ac3507cefac21a5ab5dcad417b66` |
