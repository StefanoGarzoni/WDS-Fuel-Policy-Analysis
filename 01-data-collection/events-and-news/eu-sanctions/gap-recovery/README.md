# eu-sanctions post-S09 recovery (P01-P05, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Discrepancies](../DISCREPANCIES.md) · [Protocol](../../../POST_S09_RECOVERY.md) · [Category recovery](../../gap-recovery/README.md)

Additive workspace for the post-S09 gates. Nothing certified in `eu-sanctions-S09-v1` is changed; `raw/` is not read or written. This folder is not a dataset of its own.

## P01 — baseline and audit (completed 2026-12-05)

Produced by [../../gap-recovery/p01_audit.py](../../gap-recovery/p01_audit.py) (offline, deterministic, `selftest` PASS): [post_s09_audit.json](post_s09_audit.json) and [post_s09_targets.json](post_s09_targets.json).

**Baseline.** All 40 fingerprints of the certificate match: 38 committed files equal the working tree and the Git blobs of commit `4c08645a`; the 2 generated loaders (not in Git) equal their local rebuilt copies. Regression on 2026-12-05: `acquire_eu_sanctions.py verify` **VERIFY PASS** (11 manifests). The dataset has no separate certify script; the fingerprint check covers its S04-S06 outputs.

| Table | Loaded = certified |
| --- | ---: |
| `policy_events` (this source) | 307 (Iran 161, 2007-02-28 to 2026-07-31; Russia 146, 2014-07-31 to 2026-11-26) |
| `sanction_energy_provisions` | 466 |
| `sanction_act_regimes` | 310 (3 acts in both regimes, EUS-008) |

**Audit findings.** No duplicate keys or physical duplicates; one event per CELEX. 51 corrigendum events are linked to their acts, not counted as measures. `effective_date` NULL for 52 events (corrigenda and EUS-004); `application_date` NULL in 435 and `transition_end_date` in 404 provisions: set only from verbatim phrases, NULL is never "no date" (EUS-007). 161 events have no provision row (mostly decisions and corrigenda), 7 of them needed for crude oil (EUS-005). Conflicting vintages: consolidated versions are a cross-check only (C9 200/200).

## Exact gaps

| ID | Gap | Count | Class | Owner download |
| --- | --- | ---: | --- | --- |
| EUS-G1 | Acts published after the acquisition (retrieval 2026-12-04) | to be measured | P02 search (Cellar refresh) | no (automated, permitted) |
| EUS-G2 | Crude-oil acts with no provision row | 7 acts | P05 derived (S06 rule change) | no |
| EUS-G3 | Multi-date provisions with NULL dates | 30 columns | known limit by design | — |
| EUS-G4 | Own snapshot of the EUR-Lex legal notice (WAF challenge) | 1 page | P02 (one plain retry, else owner browser save; no bypass) | only if the retry is challenged |
| EUS-G5 | Corrigenda without an English text | 232 | known source limit | — |
| EUS-G6 | Refined-product join not run | 1 join | P03 review (no acquisition) | no |
| EUS-G7 | 1970-01-01 to the first act of each regime | 0 acts | out of scope (D5) | — |

**Proposed P02/P03 (P01 text):** one Cellar refresh (EUS-G1) with the legal-notice retry (EUS-G4); EUS-G2 and EUS-G6 are code/analysis work for P05/P06. Results below.

## P02-P05 — results (2026-12-05, owner-approved plan, no owner input needed except EUS-G4)

Nothing certified changed: the new snapshot is in `gap-recovery/raw/`, which the v1 scripts never read (the v1 acquire module is imported with its `RAW` pointed here). No SQL was run; no migration was added.

**P02 acquisition** — [acquire_post_s09.py](acquire_post_s09.py) `refresh` (same Cellar SPARQL queries, user agent and spacing as v1), then `verify` **PASS**. Snapshot `raw/20261205T120509Z/`, manifest `raw/SNAPSHOT_MANIFEST_20261205T120509Z.csv`: 29 rows, 28 ok (14 SPARQL results, 14 metadata files) and 1 blocked.

| Gap | Result |
| --- | --- |
| EUS-G1 | `diff`: **0** CELEX in the refreshed relations that are neither stored nor in `s03_related_acts_review`. All 14 SPARQL CSVs are byte-identical to the v1 results of `raw/20261203T221412Z`. No new act as of 2026-12-05T12:05Z. |
| EUS-G4 | The one plain retry of the legal notice got the WAF challenge again (`blocked: challenge page`, no bytes stored). Not bypassed. Goes to the owner handoff ([OWNER_HANDOFF_20261205.md](../../gap-recovery/OWNER_HANDOFF_20261205.md)) as one browser save. **D24 (2026-12-05): not requested by the owner**; EUS-002 stays open (documented limit). |

**P03 review, EUS-G6** — [eus_g6_refined_join.py](eus_g6_refined_join.py) (offline, `selftest` PASS, two runs byte-identical) joins the 307 acts with the certified Category 1 refined-wholesale series, in EUR/L as stored and never spliced: `FIGISC_MONTHLY_CIF_MED` (2000-01 to 2024-05, `wholesale_recovery_observations.csv.gz`) and `MIMIT_MONTHLY_CIF_MED` (2024-01 to 2026-10, `wholesale_observations.csv.gz`). The quotes are monthly averages, so `prev_month_value` (month before the OJ publication) is the only leakage-safe feature; `publication_month_value_descriptive` is descriptive only. Output [eus_g6_refined_join.csv](eus_g6_refined_join.csv): 1,228 rows (307 acts × 2 series × petrol/diesel), SHA-256 `55417abce5c373bc83a36bcac281d05a413fee475ac228318e290a05835573b3`; every act has a leakage-safe quote from at least one series (146 of 146 acts with energy provisions); 588 rows are empty because a series does not cover the month (no value imputed).

**P05 derived, EUS-G2** — [build_post_s09.py](build_post_s09.py) (`selftest` PASS) writes [gr_sanction_energy_provisions.csv](gr_sanction_energy_provisions.csv): 7 rows, one per EUS-005 act needed for crude oil (32015R0229, 32015R1328, 32016R0031, 32015D1337, 32016D0036, 32012R1067, 32024D2026), SHA-256 `74dd9a9cd9b0491e9f72985c75bab3372f2839d0febc9f8ffd2fa90ae40081a4`. Rule `by_reference_v1` (column `product_terms_basis`): `product_terms` is taken from the provision the act amends or renews (verbatim reference phrase in the act, target rows in the v1 export, e.g. Article 12(1)(b) of 267/2012 = `IR:32012R0267/art_12`; the chain 28a(b) → 12(1)(b) is checked), never typed by hand. Dates follow the v1 verbatim rule: transition end 2014-12-31 (32012R1067), 2016-01-14 (32015D1337), 2016-01-28 (32016D0036); the others NULL. The rows keep the v1 source ID and snapshot SHA because they describe v1 events; whether table 070 takes "by reference" product terms is a P06 decision (no DDL change made).

**Exclusions:** none beyond the known limits (EUS-G3, EUS-G5, EUS-G7).

## P06-P07 — SQL gate and post-S09 certificate (2026-12-05)

**P06 decision:** the 7 rows go to a new table `wds.sanction_energy_provisions_by_reference` (migration [076](../../../database/schema/076_sanction_provisions_by_reference.sql)), not 070, because 070 keeps product terms printed in the provision and the certified v1 loader asserts 466 rows for the v1 source ID. [build_loader_post_s09.py](build_loader_post_s09.py) (`selftest` PASS; reuses the v1 S07 builder) writes [load_post_s09_sqlserver.sql](load_post_s09_sqlserver.sql); checks in [validate_post_s09.sql](validate_post_s09.sql); runner [../../gap-recovery/run_p06_sql.sh](../../gap-recovery/run_p06_sql.sh) `eu-sanctions`. Result in [P06_SQL_RUN.log](P06_SQL_RUN.log): **ALL CHECKS PASSED** (SQL Server 2022 RTM-CU28, 77 migrations; 7 rows, second pass 0; 11/11 checks incl. rule lineage in SQL; exact readback; EUS-G6 join recomputed in SQL = 1,228 rows of the CSV; 5 negative checks; every other source unchanged).

**P07** — [CERTIFICATION_POST_S09.md](CERTIFICATION_POST_S09.md): `eu-sanctions-S09-v1+post-s09-r1`, 7 by-reference rows and the EUS-G6 join; EUS-005 closed for the 7 needed acts; `certify_post_s09.py verify eu-sanctions` PASS.
