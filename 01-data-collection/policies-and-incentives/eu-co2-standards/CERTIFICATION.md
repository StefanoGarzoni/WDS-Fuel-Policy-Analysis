# EU new-car and van CO2 fleet standards — S09 Certification

**Version:** `eu-co2-standards-S09-v1` · **Date:** 2026-12-02 · **Status:** Analysis Ready for the defined subset below.

## Certified scope

| Table | Rows | Content |
| --- | ---: | --- |
| `wds.policy_events` | 23 | Regulations (EC) No 443/2009, (EU) No 510/2011, (EU) 2019/631 and the 20 acts Cellar records as amending them (7 Parliament-and-Council regulations, 15 Commission delegated regulations, 1 Commission regulation), 2009-04-23 → 2025-06-17 |
| `wds.fleet_co2_targets` | 27 | Fleet-wide figures printed in Art. 1, Art. 4(1a) and Art. 8(2): 443/2009 (120 g objective, 130 g, 95 g from 2020; 95 g rewording by 333/2014), 510/2011 (175 g, 147 g from 2020; rewording by 253/2014), 2019/631 (95/147 g from 2020; 15 % for 2025; 37,5 %/31 % for 2030; ZLEV 15 % 2025 and 35 %/30 % 2030; EUR 95 premium), 2023/851 (55 %/50 % 2030, 100 % 2035, ZLEV 25 %/17 % 2025-2029), 2025/1214 (2025-2027 averaging) |

**What is certified:** each target row states what the cited Official Journal provision says, as printed, with its original unit; legal events carry signature, OJ publication and entry-into-force dates parsed from the act and matched to Cellar metadata; wording versions are dated by entry into force and their end becomes visible only when the ending act is published.

## Evidence

| Stage | Evidence |
| --- | --- |
| S01-S02 | [README.md](README.md) requirements and source assessment |
| S03 | `raw/`: 3 snapshots (`20261202T150718Z` 32 files, `20261202T151407Z` 5, `20261202T151445Z` 1), manifests with SHA-256, bytes, UTC retrieval time; `python -I acquire_eu_co2_standards.py verify` passes |
| S04 | [processed/S04_PROFILE.md](processed/S04_PROFILE.md); migration [061](../../database/schema/061_fleet_co2_targets.sql) |
| S05 | `python -I test_eu_co2_standards.py`: 15/15 OK, including the independent consolidated-text cross-check; [QA report](processed/S05_QA_REPORT.md) |
| S06 | `processed/` outputs; `corrections.json` = `[]` |
| S07 | `bash run_sql_validation.sh` on 2026-12-02, Microsoft SQL Server 2022 (RTM-CU28) 16.0.4325.4 in a throwaway container (random one-off password, never stored; container removed): migrations 001/049/061 and loader run twice, `LOADED events=23 targets=27` both times; 4 negative checks rejected (altered value, non-positive value, inconsistent period, unknown event). [Log](processed/S07_S08_SQL_RUN.log) |
| S08 | 28/28 checks in stage A (alone) and stage B (with ev-incentives 28, environmental-regulations 35, afir-charging-mandates 17 events in the shared `wds.policy_events`): forecast-safe `known_at` counts at 10 dates, value switches on publication (2030 car target 37,5 → 55 % on 2023-04-25; 95 g rewording on 2014-04-05), repealed and deleted wordings dropped on publication of the ending act, no future leakage, as-of join from 69 other-source events with no fan-out, equal dates for shared CELEX codes |

**Fingerprints (SHA-256):**

| File | SHA-256 |
| --- | --- |
| `processed/eu_co2_events.csv` | `6165b9c2a15106487286ee06bfbec36f1eb9325f085526a2e6862f95e5da660f` |
| `processed/eu_co2_fleet_targets.csv` | `efe36bcd4337444b78e2400bbed422c2833c09c67f8445dc1ae3da40839aa072` |
| `processed/act_inventory.csv` | `1eac29ffdc8b20829520563d93e87bba5e6009f698517a2a60a4e2dff1deebb7` |
| `load_eu_co2_standards_sqlserver.sql` | `0a1b571429b5409a2f72db78ce6561ae169dcc7392ca9c4a1f3a64d4dbf49e13` |
| `database/schema/061_fleet_co2_targets.sql` | `8fd16b122a28655f835e1c6c0a8421e05e14ac482f10467a5d3caac356d18ed0` |
| `validate_eu_co2_standards_s08.sql` | `40febef049aa6ca391a107dc974c2b8909e97706b2c139b34acdf1376fbf258d` |

## Limits (not certified)

- `announced_date` NULL for all events: Commission proposals not acquired (EUC-001).
- Not normalized: Annex I formulas, Art. 4 phase-in, super-credits, eco-innovation, derogations, 2012-2018 tiered premiums (EUC-003); absolute 2025/2030/2035 g CO2/km values, which depend on Commission 2021 reference decisions (EUC-004).
- EEA manufacturer performance data excluded (EUC-005). No EU fleet CO2 regulation before 2009; non-binding precursors not acquired (EUC-006).
- Coverage ends with the acts Cellar listed on 2026-12-02 (EUC-007); EUR-Lex reuse terms are evidenced by the afir-charging-mandates notice snapshot of 2026-12-01 (EUC-008).
- NEDC and WLTP values are not comparable and are not converted.
- SQL executed only in a disposable container; **no persistent database deployment is implied**.

**Migration renumbering (2026-12-02):** the migrations were renumbered before the first push because `origin/main` had meanwhile taken 056/057 (electricity): 060_fleet_co2_targets → 061. Only file names and number references changed; no table, column, constraint or data change. Tests and `run_sql_validation.sh` were re-run after renaming with identical results ([log](processed/S07_S08_SQL_RUN_v2.log)); earlier logs keep the old numbers.

**Post-S09 note (2026-12-03):** additive certificate `eu-co2-standards-GR1` for 10 events and 28 target rows under a companion source, without changing this scope: [gap-recovery/CERTIFICATION_GAP_RECOVERY.md](gap-recovery/CERTIFICATION_GAP_RECOVERY.md).
