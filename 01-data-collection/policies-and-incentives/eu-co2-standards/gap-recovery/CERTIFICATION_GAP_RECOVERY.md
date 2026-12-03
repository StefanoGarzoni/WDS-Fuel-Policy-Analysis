# eu-co2-standards gap recovery - additive S09 certification

**Status: additive S09 (2026-12-03), version `eu-co2-standards-GR1`, valid only for the rows listed below.** It does not replace or modify [`eu-co2-standards` S09 v1](../CERTIFICATION.md): the files fingerprinted there are re-hashed by [test_gap_recovery.py](test_gap_recovery.py) and are unchanged, and the v1 [corrections.json](../corrections.json) stays empty. Read the [gap-recovery README](README.md) and the [open issues](../DISCREPANCIES.md) before use. Completeness is not claimed. Dataset status: **post-S09 reviewed** (P01-P07).

## Certified additions

| Addition (source `POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY`) | Rows |
| --- | ---: |
| Legal events: Recommendations 1999/125/EC, 2000/303/EC, 2000/304/EC; Decision No 1753/2000/EC; Implementing Decision (EU) 2023/1623; pending proposal COM(2025) 995 (`announced_date` 2025-12-16 only) | 6 |
| Legal events copied from v1 with identical dates (443/2009, 510/2011, 333/2014, 2019/631), setting events of the super-credit rows | 4 |
| `FLEET_WIDE_TARGET` 2025/2030 from 2023/1623 Annex II: 93,6 / 49,5 g CO2/km (M1), 153,9 / 90,6 g CO2/km (N1) | 4 |
| `RECOMMENDED_COLLECTIVE_TARGET` 140 g/km CO2 (ACEA by 2008; KAMA, JAMA by 2009), non-binding | 3 |
| `SUPER_CREDIT_MULTIPLIER` 443/2009 Art. 5 (2012-2016), 510/2011 Art. 5 (2014-2018), 333/2014 Art. 5a and 2019/631 Art. 5 (2020-2023) | 18 |
| `SUPER_CREDIT_CAP` 7,5 g CO2/km 2020-2022 (333/2014, 2019/631); `SUPER_CREDIT_VEHICLE_CAP` 25 000 vans (510/2011) | 3 |
| Source snapshots registered for this source (5 v1 raw files, 7 gap-recovery raw files) | 12 |

```sql
SELECT * FROM wds.fleet_co2_targets_known_at(@as_of) WHERE source_id='POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY';
```

Conditions of use:

1. The 4 `announced_date` resolutions in [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) and [corrections.json](corrections.json) (443/2009 2007-12-19, 2019/631 2017-11-08, 2023/851 2021-07-14, 2025/1214 2025-04-01) are **not applied in SQL**; the v1 rows keep NULL. 510/2011 (EUC-011), 253/2014 and 333/2014 (EUC-012) stay open.
2. Filter by `source_id`. The v1 S08 check `no_target_attached_to_another_source_event` fails by design when both sources are loaded (EUC-015); `known_at` partitions by source.
3. Recommendation rows are non-binding and have a separate metric; never pool them with `FLEET_WIDE_TARGET` or `FLEET_AVERAGE`. Rows of acts without an entry-into-force provision use `wording_valid_from` = OJ publication and `effective_date` NULL (EUC-016).
4. 2023/1623 values are printed figures computed by the Commission under Annex I of 2019/631 (2030 after 2023/851); they are WLTP-based and not comparable with the NEDC 95/147 g of 2020. No absolute 2035 value exists in an adopted act.
5. COM(2025) 995 is a proposal: no target row, no public-known date (EUC-013).

## Still excluded or open

EUC-003 phase-in shares (EUC-014, owner key decision), tiered premiums, formulas, eco-innovation, derogations; EUC-005 EEA data; EUC-006 1970-1998 (bounded search, not a proven absence); EUC-008 reuse notice (bot-check, not bypassed); EUC-009/EUC-010 resolved locally, published only when committed; EUC-011 to EUC-013.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| P01 | [Baseline](P01_BASELINE_20261203.json): 0 duplicates, 0 zeros, 50/50 arithmetic and date checks, every open issue quantified |
| P02-P04 | Bounded search logged in [P02_SEARCH_LOG.txt](P02_SEARCH_LOG.txt) and the [README](README.md); 3 snapshots in `gap-recovery/raw/`, 44 files equal to their manifest SHA-256 and size, 6 failed requests kept in the manifests |
| P05 | [15/15 checks](processed/S05_GAP_RECOVERY_QA_REPORT.json) (v1 fingerprints, v1 suite 15/15, deterministic rebuild, quotes, values, years, keys, lineage, dates, exact-key corrections); mutation check fails as expected |
| P06 | Disposable SQL Server 2022 (RTM-CU28, 16.0.4325.4), exit 0 ([log](processed/P06_SQL_RUN.log)): v1 regression (loader twice, S08 28/28), additive loader twice, 27/27 alone and with three other policy sources, one documented v1 interaction, 3 negative checks |
| P07 | Ledger updated (EUC-001/003/004/006/007/008/009/010 statuses, EUC-011 to EUC-016); registry row, ER and database README synchronized; no new DDL |

## Review limits

- Transcription and review by an AI agent; **no independent human review**. Tests prove that each value and year occurs in the cited hashed text, not legal interpretation beyond the printed wording.
- Not committed or published at certification (owner gate). Byte form: every file below is LF in the working tree and `-text` (the shell script `eol=lf`) in [.gitattributes](.gitattributes); `gap-recovery/raw/**` is `-text` by the root `.gitattributes`.
- EUR-Lex reuse terms rely on the afir-charging-mandates notice of 2026-12-01 (EUC-008). Any change to a file below, or a new vintage, requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [build_p01_baseline.py](build_p01_baseline.py) | `7cf70304868684d29de2507f219e983f0aaee43cecac5203e7f9e59262e2f059` |
| [P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) | `b509d97ad1e823d0f8a136849a839c60285153c7832503881d39f4f48c76e062` |
| [P02_SEARCH_LOG.txt](P02_SEARCH_LOG.txt) | `75b2e957034c9aee863e6137692ed5ff651d2830329726cd5e43fb44f6deebfe` |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `373afe4c5b491dab716417fd687a2d67c53680a2148fffb9887e2d117fe90a57` |
| [build_gap_recovery.py](build_gap_recovery.py) | `582ba53142ae53d1e7dca29816f0680a20107f77fbefe5abd45219294c5ff6a9` |
| [test_gap_recovery.py](test_gap_recovery.py) | `2bed20081d0701bebaec5626874b3c210d80a77b714ff2ce586d305ba81037f7` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `87ea5c8b6c54af5b78524085f1628c474876a71600f94fc039c7379634ae1754` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `c41f09884499104f7ab2dc3e32e33f05a8dc754ef83e446ce2170b1ba956774c` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `ba1a5520d96caacd8a4f53cd09ad127859afb0b78d50fc5bf401fd58df2342ed` |
| [corrections.json](corrections.json) | `caa422ee0cb013b26115d0c96c1d80acb44038eaa0d2793b72c5c98f1d6d7b6b` |
| [gr_events.csv](processed/gr_events.csv) | `4627df6fa16896ebdc4f47c7055bed27ab56a6135244221b0ad47479f557d61c` |
| [gr_fleet_targets.csv](processed/gr_fleet_targets.csv) | `6ed6ae15edbcad337e1d04a5c637367bf5e9b8a58c530fb8b7f9aa697dbaccac` |
| [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | `b372edd1ae87f083eaf583ddc97fb7fa1f385c8b1898588d7ee9d9b3f14f81da` |
| [gr_manifests.csv](processed/gr_manifests.csv) | `82de652ee791b666881e394f50c326d03ee5cc40ba5e75b92c7978c1e1cd0aec` |
| [S05_GAP_RECOVERY_QA_REPORT.json](processed/S05_GAP_RECOVERY_QA_REPORT.json) | `740a531d03d5b2aa4d94f9d6435c1c4285de06cf972b8d2b6bac54dd04bea031` |
| [P06_SQL_RUN.log](processed/P06_SQL_RUN.log) | `60c38bc71cf4781c586d63c5d92f09ab07df977a43dc57382cdd1c3fe20f86c3` |
| [SNAPSHOT_MANIFEST_GR_20261203T161509Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T161509Z.csv) | `a47e92c43e101606d772732bdf17fe58c65e8079396cc71892db1fdc0c05c4c2` |
| [SNAPSHOT_MANIFEST_GR_20261203T161615Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T161615Z.csv) | `55146ea6616594086f1801b47c2ef604d7fbb983b36aa4b4e2fb6dbc72ba8b0a` |
| [SNAPSHOT_MANIFEST_GR_20261203T161630Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T161630Z.csv) | `b2824628a2822aeecc97595cc66c988805cc4e697ebad29b14c2134a66d9f00b` |
