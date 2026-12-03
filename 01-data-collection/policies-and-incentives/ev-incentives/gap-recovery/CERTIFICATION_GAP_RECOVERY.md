# ev-incentives gap recovery - additive S09 certification

**Status: additive S09 (2026-12-02), version `ev-incentives-GR1`, valid only for the rows listed below.** It does not replace or modify [`ev-incentives-S09-v1`](../CERTIFICATION.md); the 19 files fingerprinted there are re-hashed by the tests and unchanged. Read the [gap-recovery README](README.md) and the [open issues](../DISCREPANCIES.md#gap-recovery-updates-2026-12-02) before use. Completeness of the program's history is not claimed.

## Certified additions

| Addition | Rows |
| --- | ---: |
| New: 2013-2015 low-emission vehicle scheme (source `POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY`): legal events | 4 |
| New: grant terms (six bands in three dated wordings) | 18 |
| New: funding lines | 9 |
| Added to the v1 certified set (EVI-003, DPCM 10 June 2026): grant terms / funding lines / event | 21 / 21 / 1 |
| Added to the v1 certified set (EVI-017, DD 23 September 2024): funding lines / event | 2 / 1 |

Resulting certified totals across both sources: grant terms 105 + 21 + 18 = 144 of 189 loaded; funding lines 87 + 23 + 9 = 119 of 119; legal events 20 + 2 + 4 = 26 of 32. Exact IDs: [gr_recertified_rows.csv](processed/gr_recertified_rows.csv) for the additions to v1; every row of [gr_events.csv](processed/gr_events.csv), [gr_grant_terms.csv](processed/gr_grant_terms.csv) and [gr_funding.csv](processed/gr_funding.csv) is certified.

```sql
-- new 2013-2015 rows (all certified)
SELECT * FROM wds.v_incentive_terms WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY';
-- v1 filter without the two exclusions that EVI-003 and EVI-017 resolved
SELECT * FROM wds.v_incentive_terms
WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES'
  AND ISNULL(quality_flag,'') IN ('','VALUES_BY_REFERENCE')
  AND ISNULL(superseded_on,'19000101') NOT IN ('20200101','20200815');
SELECT * FROM wds.incentive_funding WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES';
```

Conditions of use: (1) for `DD_20240923` the proven public date is **2024-10-01**, not the stored 2024-09-24 (stored values are not rewritten); (2) the resolved `enacted_date` values are in [gr_date_resolutions.csv](processed/gr_date_resolutions.csv), not in SQL; (3) wordings 2 and 3 of art. 17-decies carry `VALUES_BY_REFERENCE`; (4) funding kinds are not additive.

## Still excluded or open

EVI-011 (rental clause), EVI-013, EVI-014, EVI-015 (date conflicts of 2020-2021), c. 77 authorisation (EVI-022), the circulars with only a list date, EVI-018 (2015 allocation of art. 17-undecies), EVI-019 (decree without entry-into-force date), EVI-021 (acts before 2013 not transcribed, 2016-2018 not searched), M1 grants from 2025 (EVI-010), completeness of 2019-2022 amendments (EVI-005).

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S03 | 43 new files, 0 failed, two manifests with URL, retrieval time (UTC), SHA-256 and size; every PDF complete and readable; the tests re-hash all of them |
| S04-S06 | [16 tests pass](processed/S05_GAP_RECOVERY_QA_REPORT.json): fingerprints of v1, manifests, every percent, cap and amount found in its Gazette text, dated wordings, funding arithmetic (15 + 35 = 50 million; 50 - 40 and 45 - 35 = 10 million), headings and entry-into-force clauses, date resolutions found in their evidence, deterministic rebuild. The 23 v1 tests still pass. No v1 value changed |
| S07 | Disposable SQL Server 2025 (17.0.5065.9): v1 schema and loader twice, additive loader twice with full loaded-column reconciliation (4 / 18 / 9 rows), v1 loader and cross join rerun with the additive rows present, source-filtered v1 S08 on the combined database, altered percent rejected ([log](processed/S07_S08_GAP_RECOVERY_SQL_RUN.log)) |
| S08 | 22 additive checks pass; the source-filtered copy of the v1 S08 passes on the combined database (the unmodified v1 S08 passes on the v1-only database); 4 v1 cross-dataset checks (94 Italian BEV months, total 497,994) pass before and after |
| S09 | Discrepancy decisions reviewed; ER, registry and database README synchronized; no new DDL |

## Review limits and conditions

- Transcription and review by an AI agent; **no independent human review**. The tests prove that each value occurs in the cited text, not that it is attached to the right beneficiary: the six-band structure of art. 17-decies was read from the law text.
- EVI-020 (closed): the v1 check `known_before_first_publication` would return 18 on a database holding the additive rows, because the view and function are not filtered by source. Validator by state: the unmodified `validate_ev_incentives_s08.sql` applies to the v1-only database (before the additive load); [validate_ev_incentives_s08_source_filtered.sql](validate_ev_incentives_s08_source_filtered.sql) (identical except that check is restricted to the v1 source) applies to the combined database. No check fails in either documented state. The unmodified v1 script must not be run on the combined database.
- SQL Server 2025, not 2022. The additive source ID is a companion of `ev-incentives` created only because the v1 loader and S08 script assert exact counts per ID.
- Gazette reuse terms are not verified; Normattiva pages are non-authentic and support in-force dates only (art. 17-decies version 2, 1 January 2013).
- `enacted_date` equals the document date printed in each act's heading; this is the promulgation date of a law, the date of emanation of a decree-law and the signature date of a decree. `announced_date` is empty everywhere.
- Artifacts were not committed at certification; they are now committed (bcd0573). Any change to a file below, or a new vintage, requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `c9ed4784769990fc3a73e50a0437045b33f98070d4ce9d3a03769594a51ec8e8` |
| [build_gap_recovery.py](build_gap_recovery.py) | `9eff9b98151eac5fa1de8eaf5d9a307d1fc75dea0fbc9b4b8266dd2d7897eec1` |
| [test_gap_recovery.py](test_gap_recovery.py) | `607d4a594fc7106cd331fb7dd4bb1c3b173171b9d5fd6b6d776291ae35a2504f` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `30559b905d2534d88a95c2469d959dafd88ee3ecde6d5ec0898308cb4400650c` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `ea2b6f811ea490cf295522d8ef2f138921a9ce25954592771ccd67e6157f65c0` |
| [validate_ev_incentives_s08_source_filtered.sql](validate_ev_incentives_s08_source_filtered.sql) | `5f2fc6dbc36257d8529c277a1a9164f2ca791d3e15675dd6995d259e0376de67` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `e05be6b1e5662408c86c905547f8d13ea9aa13cea6e0458fc8c3d91f2957be5b` |
| [corrections.json](corrections.json) | `a72073a904e29e1d0a9d3aa8061ae9b1be17a152923e1e7d0d7cb58718f0a250` |
| [gr_program.csv](processed/gr_program.csv) | `b08d5c48acddc58493854cc71cdafd5a9bd2ae9a955aef477689cfd7035f7425` |
| [gr_events.csv](processed/gr_events.csv) | `bde8fdffbfa08f797407e9f8a164d61ffa8b501f75dca0bdc3013e1a1acc8839` |
| [gr_grant_terms.csv](processed/gr_grant_terms.csv) | `b58e91acbaab52f9a670dd387354e3b062a06542ab6ceee92b618bb1efa72e04` |
| [gr_funding.csv](processed/gr_funding.csv) | `1d96f48f19dd5b911e24832d18488ce1843abf66f0fb4f874afee42afa34bcae` |
| [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | `dfae827948a1c062b82965241dbfdbe7717b1d8e47d0bc2778e51625fe2c86e3` |
| [gr_recertified_rows.csv](processed/gr_recertified_rows.csv) | `8fa235c0b183c2dfa69f10c0a3dd872591bac6917b3449bff3f0ceb6438e61dd` |
| [gr_amendment_scan.csv](processed/gr_amendment_scan.csv) | `28c8b640b5164bbf418c5ca302d17896a56f86a5a2361aa0c248ae10754db6b8` |
| [S05_GAP_RECOVERY_QA_REPORT.json](processed/S05_GAP_RECOVERY_QA_REPORT.json) | `4e68595260ce75f956b2a47e13ae7123d19d6c495807f7302a04ba6c2accfad5` |
| [S07_S08_GAP_RECOVERY_SQL_RUN.log](processed/S07_S08_GAP_RECOVERY_SQL_RUN.log) | `1485d44658a0fbcbcd6c84d65202b0947d1bba2ebe1b669668a3ae8f36047cc1` |
| [SNAPSHOT_MANIFEST_20261201T230017Z.csv](../raw/SNAPSHOT_MANIFEST_20261201T230017Z.csv) | `a71830b23213467159cd2e20e56f3c3a23daafb88341706198013ca8c464f6e4` |
| [SNAPSHOT_MANIFEST_20261201T230922Z.csv](../raw/SNAPSHOT_MANIFEST_20261201T230922Z.csv) | `10fb114accc1956e1d8a9e0b999b3ba0e964f91eab617714a9443ed8bbc21090` |
