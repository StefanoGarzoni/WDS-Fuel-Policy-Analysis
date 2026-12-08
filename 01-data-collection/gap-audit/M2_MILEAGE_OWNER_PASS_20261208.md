# M2 — verified mileage additive closure and partial coverage recovery

Mileage source-specific S09 additive PASS; five of six independent frozen coverage audits PASS. Original overall exit code 2 is retained as historical evidence, not reclassified. Evidence archive and all five declared output SHA/size checks verified locally; owner SQL Server version 16.0.4325.4, first 4753 cells/48 objects/3 snapshots/1 source, repeat zero, conflict rollback PASS. Both release assets fresh owner download/member readback PASS; GitHub release 474212521 asset metadata independently matched. No integrated DB or prior full baseline rerun. [SQL QA](mileage_sql_20261208.json) · [Publication manifest](mileage_publication_20261208.json) · [Exact counts/pins](M2_MILEAGE_OWNER_PASS_20261208.json).

| Coverage audit | Result 2019–2025 |
|---|---|
| EU Oil Bulletin petrol/diesel, with/without tax | 16 series, 356/365 each; identical nine dates missing |
| Ember baseline registrations | 32 x 84 complete; 2688/2688 |
| EIA selected production | 6 monthly x84 and 6 annual x7, 546/546 |
| Household electricity | 60 modern EUR series x14 = 840/840; 12 other 9/14, 57 empty represented series; distinguish legacy definitions |
| Oil sparse | Core O4000 national stocks and total partner imports, IT DE FR ES, each 84/84; broader represented series incomplete. Entirely absent native series not enumerated by sparse export |
| Nonhousehold electricity | Error 'freq': normalizer uses frequency/consumption. No data or SQL failure. Only this read-only audit requires retry. |

The full frozen coverage JSON already archived in owner commit a979ea4 (27,531,569 bytes), no repeat of the five successful scans. The new targeted runner is compiled and fixture-tested independently, with exact normalized header, decoded SHA and frozen census (287133 physical rows, 95895 numeric, 3729 series). It retrieves only the existing normalized release asset and outputs a small JSON; no SQL, no publication, no remote mutation. Once reviewed, retain both historical partial and recovered evidence. M2 remains open for nonhousehold retry and remaining source-constrained legal/coverage dispositions. M3 catalog routing now reconciled, with loader/semantic audit pending. Main unchanged.

Additional catalog issue for M3/M4: two historical electricity annex URL strings appear truncated/encoded atypically in source_catalog; do not silently change registered source identity. Reconcile against frozen original provenance and loader contract before changing any registry URL.


## Targeted recovery — PASS (2026-12-08)

[Exact owner evidence](evidence/WDS_M2_NONHOUSEHOLD_RECOVERY_20261208.json) SHA-256 `b770081245bca2d3a1afcd5c148d1605557bd7a4c1a8459dc93a0ed8f6f3faa9`, Git blob `0555bee7361df82806126619b3431bde6d9730f1`, 83,752 bytes. Reviewer independently checked all 198 series, period set consistency, distributions and SHA. Owner exit 0. 287133 physical rows and 95895 numeric across frozen source. Seven modern bands × four countries × three tax treatments × 14 semesters = 1176 expected; 1173 numeric. Only DE `MWH_GE150000` 2019-S1 missing under three tax treatments. `TOT_KWH` 12 series each 9/14 (2021-S2 onward), 102 represented legacy/other bands empty in study window; do not infer missing data outside those represented keys, do not impute or sum bands. All six independent frozen coverage audits now PASS, original partial report retained. No SQL or raw-source refresh. [Recovery detail](M2_NONHOUSEHOLD_RECOVERY_PASS_20261208.md).
