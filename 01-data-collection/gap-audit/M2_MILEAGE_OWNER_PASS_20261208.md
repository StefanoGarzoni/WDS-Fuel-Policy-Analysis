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
