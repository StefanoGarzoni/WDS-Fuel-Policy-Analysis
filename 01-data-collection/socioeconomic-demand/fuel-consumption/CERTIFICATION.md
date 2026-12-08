# S09 certification — MASE domestic petroleum consumption (R9-R3, 2026-12-04)

**Status: S09 — Analysis Ready for the selected original-source scope.** Tested code commit `9cde30c1a638989041005352a8d0f0402c64ddc3`; SQL Server 2022 `16.0.4325.4`, fresh isolated database. Main schema pin `d173156968dd85803712bc2b99265874a11e0c21`. All 68 prior migrations and seven MASE DDL batches executed. Canonical migration [historic 069](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/eebb2382c5876c9420f3aa19f054307dfe5dd544/01-data-collection/database/schema/069_fuel_demand.sql) is byte-identical to the executed historical draft (the historical comments remain to preserve that identity). Migration 068 is copied unchanged from main into this isolated branch; no prior migration changed, no main write. This is not a permanent deployment or B01–B06 integration/restore certificate.

## Frozen original scope and rights

[Exact private release asset manifest](processed/r9_sql_evidence/publication.json): two R4 assets and two R9 delta/Istat assets independently downloaded by owner and SHA-verified; R3 cached bytes checked again. 722 SISEN original snapshots (712 baseline + ten monthly preliminary 2026), two Istat PDFs with attribution, three source identities. All core national definitive months 2002–2025; Tab.9 series 2014–September 2026; separate preliminary national series January–October 2026. Historic HTML, BEN road quantity/energy and selected annual Istat comparisons retained with native units, periods, product/geography and evidence. 75 Istat values distinct source scopes, private noncommercial academic reuse conditions; 138 UNEM comparison positions excluded from canonical redistributable data pending permission. 1996–2002 bulletin probes yielded no selected links; no claim of absolute absence. July 2023 Tab.11 erroneous file remains a gap. 13 same-definitive conflicts unresolved, 24 preliminary numeric/definitive blank and four legacy mixed-state keys explicitly unselected. BEN flags, unknown units, original nonnumeric tokens and four high-precision decimals retained. No inferred publication date, zero imputation or cross-family equivalence. See [R8](R8_PRELIMINARY_DELTA_20261204.md), [R9](R9_SQL_GATE_20261204.md), [discrepancies](DISCREPANCIES.md).

## Real SQL verification

| Entity | Verified rows |
| --- | ---: |
| Sources | 3 |
| Snapshots | 724 |
| Value/state candidates | 983,925 |
| Distinct native keys | 982,902 |
| Physical evidence | 1,074,148 |
| Decisions | 1,023 |
| Core references | 1,353 |

Actual SQL full typed-row multiset SHA matches input twice for all six tables; second load inserted zero in all tables. Rollback conflict detected and new snapshot rolled back; original exact readback preserved. Zero orphan facts/decisions, duplicate resolved keys, flagged or unselected resolved records, false precision projections or untrusted constraints. 982 definitive preferences verified. Core 864 annual + 459 Tab.9 + 30 preliminary; all amounts exact, October 2026 values 841000, 1892000, 137000 tonnes. Actual contextual monthly join with existing MASE price scope 168/168 Italy 2019–2025, 740 price records unchanged. No conversion between incompatible volume/mass/energy measures.

Owner archive SHA `0681038c55d3f384951a21a78e952d55cfefc78e72c43c02a6d66339c0f9901f`, 13 files CRC PASS. Reviewer compared all six input/first/second digests, counts, rollback and join evidence. [Evidence index](processed/r9_sql_evidence/manifest.json) pins all 13 files; six decisive original JSON members committed byte-identically, verified by Git blob identity: [SQL](processed/r9_sql_evidence/sql.json), [join](processed/r9_sql_evidence/join.json), [assembly](processed/r9_sql_evidence/combined_assembly_qa.json), [result](processed/r9_sql_evidence/result.json), [environment](processed/r9_sql_evidence/environment.json), [publication](processed/r9_sql_evidence/publication.json). Full original evidence ZIP published 2026-12-04 in private release `cat4-mase-r8-delta-20261204` (asset 833685511, 25,398 bytes); owner fresh readback PASS and reviewer API digest independently matched. See evidence index for pins. Source assets and data replay instructions are all in GitHub; no owner-only raw dependency for this selected scope.

## Rebuild from published assets

Retrieve the four exact assets listed in publication.json using authenticated `gh release download <tag> --repo StefanoGarzoni/WDS-Fuel-Policy-Analysis --pattern <name> --dir <assets>` and verify their SHA-256. Use Python 3.11 and pinned [requirements](requirements-sql-r9.txt). In this dataset directory, with all four assets in the working directory and fresh output dirs:

```sh
python normalize_mase_legacy.py --source-package WDS_MASE_SISEN_ORIGINALS_R4.zip --out legacy
python review_mase_r6.py --primary WDS_MASE_PRIMARY_CANDIDATE_R4.zip --originals WDS_MASE_SISEN_ORIGINALS_R4.zip --out r6
python prepare_mase_r7.py --primary WDS_MASE_PRIMARY_CANDIDATE_R4.zip --originals WDS_MASE_SISEN_ORIGINALS_R4.zip --legacy legacy --r6 r6 --out r7
python normalize_mase_delta_r8.py --delta WDS_CAT4_MASE_R7_GAPS_20261204-113740_EVIDENCE.zip --primary WDS_MASE_PRIMARY_CANDIDATE_R4.zip --originals WDS_MASE_SISEN_ORIGINALS_R4.zip --out r8
python build_istat_comparison.py --verify-package WDS_MASE_ISTAT_COMPARISON_R9.zip
python assemble_mase_r8.py --r7 r7 --r8 r8 --out combined
```

Compare all five combined CSV SHA/counts to the exact owner assembly report; only QA JSON line ending canonicalization permitted as R3 documented. For dataset-scope integration in an isolated fresh database with schema 001–069, use the tested `load_mase_r9.run(conn, Path("combined"), Path("WDS_MASE_ISTAT_COMPARISON_R9.zip"))` with a pyodbc connection, autocommit=False, and no existing rows for the three source scopes (loader performs first-load and repeat-zero checks). Existing price source is independently verified in the historical gate. The original owner gate at the tested commit remains reproducible with its pinned handoff and source assets; direct asset replay above avoids dependence on local handoff. B01–B06 adapters/full category build, backup and restore are subsequent gates. Reconcile branch with current main before any combined build.

Current numbered integration: [078](../../database/schema/078_fuel_demand.sql) is the same exact DDL blob `2b175b3a12018bf3ed20592a594262e327a6dde7`, renumbered only after preserving main 001–077. Historical 001–069 test remains at its original commit; new all-migration schema gate pending. [Integration checkpoint](../CAT4_NUMBERED_INTEGRATION_20261207.md).


2026-12-08: [81-migration gate](../CAT4_NUMBERED_FULL_PASS_20261207.md) PASS, four input assets remotely rechecked; original certificate unchanged, full integrated rebuild/restore pending. [Shared scope certification](../CAT4_S09_CERTIFICATION_20261208.md).
