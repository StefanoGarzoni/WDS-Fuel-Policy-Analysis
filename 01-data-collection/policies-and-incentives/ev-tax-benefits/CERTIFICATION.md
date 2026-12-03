# EV ownership-tax benefits — S09 Certification

**Status: S09 · Analysis Ready (2026-12-02), version `ev-tax-benefits-S09-v2`, only for the certified scope below.** It supersedes `ev-tax-benefits-S09-v1` (same day, 15 rows / 7 events). It states what the cited legal texts say. It does not say which rule a given vehicle owner paid under. Since regionalization, Italian regions and autonomous provinces set their own ownership-tax rules, and only Piemonte, Valle d'Aosta and Trento are acquired.

Source ID `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS`. Snapshots:
- `raw/20261202T142812Z/`: 32 files (v1).
- `raw/20261202T151342Z/`: 32 files (v2 extension).

Each snapshot has a manifest with the SHA-256 and retrieval time of every file.

## Certified scope

| Jurisdiction | Provision | Rows | Validity covered |
| --- | --- | ---: | --- |
| IT (national) | DPR 39/1953 art. 20: five-year exemption for electric vehicles | 3 | 1953-02-25 → present, every version |
| IT (national) | L. 449/1997 art. 17 c. 5 lett. b: one quarter of the tax after the exemption | 6 | 1998-01-01 → present, every version |
| IT-21 Piemonte | l.r. 23/2003 art. 5 c. 2 lett. g: exemption | 6 | **2004-05-18 → present, gap-free** (4 Arianna wordings, the 2016 gazette wording, plus 1 undated current text). Before 2004-05-18 letter g names no electric vehicle. |
| IT-23 Valle d'Aosta | l.r. 16/2019 art. 12, then l.r. 28/2023 art. 9 c. 7–9: three further exempt years after the national five | 2 | 2019-10-23 → present, gap-free |
| IT-TN Trento | l.p. 10/1998 art. 4 c. 6 duodecies: national five-year exemption also for first registration abroad | 1 | 2025-01-01 → present |
| DE (federal) | KraftStG § 3d Abs. 1 and Abs. 4: ten-year exemption, registration window to 2030-12-31, cap 2035-12-31 | 2 | current consolidation only (undated) |
| ES (national) | RDL 2/2004 art. 95.6 a–b: optional municipal reductions up to 75 % (not EV-specific) | 2 | 2004-03-10 → present |
| Events | 4 IT national acts; 4 Piemonte acts (l.r. 9/2004, 31/2015, 18/2017, 33/2023); 2 Valle d'Aosta acts; 1 German amendment; 1 Spanish act | 12 | — |

```sql
SELECT * FROM wds.policy_benefits WHERE source_id='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS';
SELECT * FROM wds.policy_events   WHERE source_id='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS';
```

How to read it:
- `payable_share` is the share of the ordinary tax still due (0 = exemption).
- `max_reduction_pct` is only a ceiling that municipalities may adopt (Spain).
- `duration_years` = 3 in Valle d'Aosta counts the years **after** the national five (`duration_start_basis = AFTER_NATIONAL_EXEMPTION`).
- For legal as-of joins, use `wds.policy_benefits_in_force_on(@d)`. It returns at most one exemption text per region per day, and it excludes the 3 undated current consolidations.
- For forecasting, use `wds.policy_benefits_known_at(@t)`. Nothing was observed before 2026-12-02 14:28Z. The rows added in v2, and the two rows whose end date comes from a v2 snapshot, only become visible at 15:13–15:14Z.
- Normattiva, Arianna, the Valle d'Aosta Council database, the Trento provincial code and gesetze-im-internet are official but non-authentic consolidations (`text_status`). The printed gazette prevails.

Flagged rows:
- **Piemonte**: duration ambiguous in the 2016-and-later wordings (DISC-EVT-001).
- **Germany**: no history (DISC-EVT-002).
- **Trento**: the powertrain follows from the reference to DPR 39/1953 art. 20, not from the comma's own words.
- **Spain**: an enabling rule, not an EV benefit.

## Not covered

- **France**: Légifrance returns HTTP 403, PISTE needs credentials, and the LEGI bulk dump is disproportionate.
- **Lombardia**: the act is blocked. Only an official circular paraphrase was acquired, as evidence (DISC-EVT-005).
- **Bolzano**: `robots.txt` disallows everything.
- **The other 16 regions**: not assessed.
- **All municipal parking benefits.**
- **German § 3d wordings** before the current consolidation.
- **Spanish municipal ordinances.**
- **Registration-tax benefits.**
- **Hybrid, gas and hydrogen benefits.**

A missing row never means that no benefit existed. See [S02_SOURCE_ASSESSMENT.md](S02_SOURCE_ASSESSMENT.md).

## Executed gates

| Gate | Evidence | Result |
| --- | --- | --- |
| S01 requirements | [README](README.md#requirements-s01) | Defined 2026-12-02 |
| S02 sources | [S02_SOURCE_ASSESSMENT.md](S02_SOURCE_ASSESSMENT.md) | v1: 6 selected, 6 rejected/blocked. Round 2: 4 more selected, 6 assessed and not acquired, each with a reason |
| S03 acquisition | `raw/SNAPSHOT_MANIFEST_20261202T142812Z.csv`, `raw/SNAPSHOT_MANIFEST_20261202T151342Z.csv` | 32 + 32 files saved, SHA verified by test. 3 blocks recorded in each run, none bypassed |
| S04 profile/design | [processed/S04_PROFILE.md](processed/S04_PROFILE.md), DDL 058 + [060](../../database/schema/060_policy_benefits_validity_basis.sql) | Done. 060 only widens the validity-basis CHECK |
| S05 quality | `python -I test_ev_tax_benefits.py -v` | 17/17 OK; [report](processed/S05_QA_REPORT.md) |
| S06 normalization | [processed/S06_NORMALIZATION_NOTES.md](processed/S06_NORMALIZATION_NOTES.md) | 22 + 12 rows, reproducible, no correction |
| S07 database | [processed/S07_S08_SQL_RUN_v3.log](processed/S07_S08_SQL_RUN_v3.log) | SQL Server 2022 disposable container: loaded (22 + 12), second pass inserts 0, negative checks pass |
| S08 integration | [processed/S08_INTEGRATION_VALIDATION.md](processed/S08_INTEGRATION_VALIDATION.md) | 26/26 checks, including the as-of join of 14 ev-incentives events and the regional one-text-per-day checks |
| S09 regression | tests + SQL re-run on 2026-12-02 | Pass |

Release gates passed for the certified scope: **Validated Dataset** (S01–S06), **Integrated Dataset** (S07–S08), **Analysis Ready** (S09). No persistent database deployment is claimed. The v1 run log (`processed/S07_S08_SQL_RUN.log`) is kept as the history of v1.

## Re-certification triggers

Any of the following:
- a new snapshot (a new acquisition run);
- access to Légifrance, NormeLombardia, LexBrowser or the BGBl;
- any new region or municipality;
- a decision on DISC-EVT-001.

**Migration renumbering (2026-12-02):** the migrations were renumbered before the first push because `origin/main` had meanwhile taken 056/057 (electricity): 056_policy_benefits → 058, 058_policy_benefits_validity_basis → 060. Only file names and number references changed; no table, column, constraint or data change. Tests and `run_sql_validation.sh` were re-run after renaming with identical results ([log](processed/S07_S08_SQL_RUN_v3.log)); earlier logs keep the old numbers.

**Post-S09 recovery note (2026-12-03):** additive certificate [`ev-tax-benefits-GR1`](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) (Campania, 2 rows, 2 events; 9 unapplied date fills for the Piemonte events); this v2 certificate and its files are unchanged.
