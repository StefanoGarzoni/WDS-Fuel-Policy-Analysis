# Lombardy regional vehicle limitations — S09 Certification

**Status: S09 · Analysis Ready (2026-12-01), version `local-emission-zones-S09-v1`, only for the certified scope below.** It states what the cited regional acts say. It is **not** an in-force history and does **not** say which rules apply today.

Source ID `POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES`. Publisher: Regione Lombardia. Coverage: its permanent regional limitations only. **No municipal ZTL or LEZ** (including Milan Area B and Area C) and no other region.

## Certified scope

| Content | Certified | Loaded |
| --- | ---: | ---: |
| Rule rows: DGR 3606/2020 (12), 1008/2023 (16), 2634/2024 (19), Euro 5 postponement of DGR 6846/2026 (1) | 48 | 67 |
| Verbatim condition sections of DGR 3606, 1008 and 2634 | 17 | 23 |
| Municipality list rows, vintage `settembre 2026`, as printed | 560 | 560 |

```sql
SELECT * FROM wds.access_restrictions
WHERE source_id='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES'
  AND NOT (act_code='DGR_6846_2026' AND record_type<>'POSTPONEMENT')
  AND record_type<>'SCHEDULE_RESTATED_BY_LATER_ACT';

SELECT * FROM wds.access_restriction_conditions
WHERE source_id='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES' AND act_code<>'DGR_6846_2026';

SELECT * FROM wds.access_restriction_zone_municipalities
WHERE source_id='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES';
```

How to read it:
- `effective_date` is the start stated by the act. **The end of a rule is not certified**: `replaced_by_act` and `replacement_effective_date` are outside the certified fields, and the end of the 2634 text is unknown (LEZ-003).
- The three 2634 rows flagged `PLANNED_DATE_CALENDAR_LATER_CHANGED` are plans as written in 2024, not applied restrictions.
- The postponement row certifies only that DGR 6846 postpones "diesel Euro 5" limitations to 2027-10-01. It defines no category, area or hours (LEZ-004).
- Apply exemptions and derogations from the condition texts. Rows repeat across acts: never count or sum across acts.
- Municipality lists must not be joined to earlier restriction dates (LEZ-005). Completeness of Fascia 2 is not claimed: the printed table skips number 280 (LEZ-012).

## Excluded and not covered

| Excluded rows | Reason |
| --- | --- |
| 16 annex rules and 6 condition sections of DGR 6846/2026 | The annex applies from BURL publication, not acquired (LEZ-003) |
| 3 Euro 5 rows attributed to DGR 4843/2025 | Taken from the recitals of a later act; the 4843 annex was not acquired (LEZ-002) |

**Consequence:** the newest regional regime is missing from the certified subset. A missing row never means that no restriction existed. Not covered: acts before DGR 3606, intermediate amendments (LEZ-008), temporary measures, road exclusions and maps (LEZ-011), enforcement data, "in force on date X" queries, persistent database deployment. No row is proven public before its retrieval on 2026-12-01.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S03 | [Requirements and source assessment](README.md); immutable snapshots with manifests |
| S04-S06 | [Profile](processed/S04_PROFILE.md), [QA](processed/S05_QA_REPORT.md): 15 tests, rerun at S09; no corrections |
| S07-S08 | Disposable SQL Server 2022: double load, reconciliation, 25 checks, two loader negative checks ([report](processed/S08_INTEGRATION_VALIDATION.md)) |
| S09 | Regression rerun on the version below; certified filters executed in SQL; discrepancy decisions reviewed; ER, registry and catalog synchronized |

## Review at S09

A second AI agent, not the transcriber, compared rule rows with the acts:
- **Rendered pages:** the annexes of DGR 3606 (12 rows) and DGR 2634 (19 rows), checking classes, fuels, vehicle groups, areas, days, hours, seasons and start dates; and the Fascia 2 list pages for the numbering gap. No difference found.
- **Extracted text only:** the DGR 1008 annex (16 rows) and the DGR 6846 operative part (postponement row). No difference found.
- **Not rechecked visually or name by name:** the condition texts and the 560 municipality names (covered by the automated tests only).

## Review limits and conditions

- **No independent human review was performed.** On 2026-12-03 the owner accepted the "Lombardy regional acts only" scope ([S01](README.md#requirements-s01)); the rest of the S01 requirements text was not individually reviewed. Neither the certified rows nor the files below changed.
- **Reuse (LEZ-013):** the regional legal notice reserves all rights unless a licence is stated. This certificate does not authorize redistribution. The owner must check the terms before sharing the originals.
- At certification the artifacts were not yet committed; they are now committed in 3b5ba97 (SQL re-run 2026-12-01 passed). The [storage contract](../../README.md#large-immutable-source-archives), subject to those source rights, is met only while the pushed bytes stay unchanged; the pushed state has not been verified.
- Any change to the files below, a new source vintage or a change in the rules requires a new version and recertification.
- Post-certification note (2026-12-03): additive version [`local-emission-zones-GR1`](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) adds DGR 4843/2025 Annex 1 under a companion source and attributes the LEZ-006 exclusion changes to DGR 6846; the S07/S08 log is un-ignored with unchanged bytes (LEZ-014). No file below changed.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [access_restrictions.csv](processed/access_restrictions.csv) | `158e44c5c3ba27899782acd93d305d9f613f7c2bd2a096bfd90dc8d1b49d1cda` |
| [access_restriction_conditions.csv](processed/access_restriction_conditions.csv) | `582a765e5a509b39faf432fe8a9a5c84085a000a9ff39932f12311fe3dff10ae` |
| [access_restriction_zone_municipalities.csv](processed/access_restriction_zone_municipalities.csv) | `74d498e0e40cbe0b818bc698ad45e8b2d179b7470baeadd0132b9359fa57085f` |
| [corrections.json](corrections.json) | `81dfee7a6c4377cc134b83d004d70499d244c65093e58f05f1c0814eb4f9a03f` |
| [acquire_local_emission_zones.py](acquire_local_emission_zones.py) | `dc9ccf1dc5f9cf7c3979ed818b0652fcd1559f68bf5240cf92e354072f8cee43` |
| [normalize_local_emission_zones.py](normalize_local_emission_zones.py) | `5e5a7534e8fa55a090f1cd2d0eb37dee9c7a2bbbe07626aea9ea78c59947264b` |
| [test_local_emission_zones.py](test_local_emission_zones.py) | `1d5a65ecb30925fa5a8c95aeb9c6eadbc4d3118d8ab9fe92b817aba3a7cfc3df` |
| [load_local_emission_zones_sqlserver.sql](load_local_emission_zones_sqlserver.sql) | `308b35ac08ed65669351b0236a012f6800f8611aacce7b825043b8b02d86bf77` |
| [validate_local_emission_zones_s08.sql](validate_local_emission_zones_s08.sql) | `7288490b39405cf07993cd504971fceb15886f5ad6be1cab1c9a4f6d636024f1` |
| [run_sql_validation.sh](run_sql_validation.sh) | `6995fd5b8bab5af9260897d8f09b174171817885a29aff586dac41f6249f2fae` |
| [S07_S08_SQL_RUN.log](processed/S07_S08_SQL_RUN.log) | `dab0049b2e43819df709048fa9e6d5b229f9c75a73fb0a138fbb9b16b6a0fd5b` |
| [SNAPSHOT_MANIFEST_20261201T170940Z.csv](raw/SNAPSHOT_MANIFEST_20261201T170940Z.csv) | `bcd3485ba224b28ee3cbe9cbc6a8d38c254838f7c07b79be59b00d72090614b2` |
| [SNAPSHOT_MANIFEST_20261201T171201Z.csv](raw/SNAPSHOT_MANIFEST_20261201T171201Z.csv) | `466ece7c4321d6078490b3d981e061eaf5500ba53c451f2f2a129dfb97a7100f` |
| [001_provenance.sql](../../database/schema/001_provenance.sql) | `813b567d603522cff52f2f52541477967e4123a6364009dae49749070f2e4a73` |
| [054_access_restrictions.sql](../../database/schema/054_access_restrictions.sql) | `d9db9fed043313a487bdf9761547f84f588c7b9f33cb3f2ed171b8ba70591e5b` |
