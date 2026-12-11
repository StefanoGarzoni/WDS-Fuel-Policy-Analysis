# OPT07 — integrated analytical acceptance

2026-12-10: OPT06B R3 archive independently opened and verified (SHA, CRC recursively, R2/R3 report identity, 141 C5 checks, six repeat receipts, three MIMIT mapping inventories). [Evidence review](evidence/opt06b_r3_review_20261210.json). Reported C4/C5 SQL candidate passed; final release explicitly not ready. Preserve the exact R3 ZIP for final immutable evidence delivery.

The R3 physical census was empty despite nonempty scoped receipts. Likely cause: untrimmed CHAR(2) sys.objects.type in Python. Never interpret the zero as the database contents or silently certify it.

## OPT07A — first live gate

[opt07a_live_census.py](opt07a_live_census.py) is a read-only candidate, pending fixed-PC execution. Reuses frozen R3/R2 helper pins and the existing analytical instance. Verifies 46 C4/migration receipts, six C5 receipts and scoped counts, 182 MIMIT partition receipts and live partition counts, global exact additive moments, constraints, full physical table census independently via sys.tables and schema catalog, baseline count floor, selected unchanged baseline counts and source IDs/counts per physical table. Exports schema and mapping inventory evidence. No reimports, DDL, permanent writes, backup/restore or Full changes. This is not a row-by-row revalidation of all baseline tables or fresh replay of C5 validators; the prior exact loader and validator evidence is reused.

## OPT07B — semantics and cross-source acceptance

Use the actual OPT07A schema/source census plus the frozen inventory (1333 year/state/province keys, 354 original brand labels, 69 family/label/unit keys). Independently reconcile territory codes and historical region membership; explicitly retain missing/unmatched and historical aliases. Maintain original fuel labels, units and self/service; unknown families (98,394,059 observations) must not be relabeled without source evidence. Brand labels are source-native until a versioned crosswalk is reviewed. Use one-to-one mappings at the appropriate time grain or mark unresolved; no fanout, implicit imputation, or destructive rewrite. Aggregate means/variance from moments, not means-of-means; preserve separate quantile and distinct-count semantics. Validate mapping completeness including explicit unresolved keys and observation conservation; compare regional/national and cross-source query samples, temporal alignment, canonical source scopes and full vs analytical capability restrictions. Finalize ER and physical dictionary from actual schema, document benchmark results, and close OPT07 only after runtime acceptance.

## OPT08–09

Implement root setup entry point, manual dependencies and SQL GUI/Python guide, backup checksums and private release manifest; independent clean restore and verification of analytical profile. Full remains distinct and not runtime-certified. No scientific results claimed during engineering.


2026-12-11 OPT07A first execution: evidence ZIP SHA-256 `bcea9933f4748c18f696eb690b87f7c6639a5d53cab5120df4de069bf05b8f9c`, CRC PASS. R3 evidence/inventory PASS; ODBC 08001/TCP 10054 at initial connect after 4.895 s. No SQL validation or persistent writes. R2 adds bounded master/target readiness retries for transient connection SQLSTATEs, verifies pinned SQL version/edition and ONLINE target, records sanitized container State and retry history, never restarts/recreates/restores the instance. Existing helper may start a stopped owned container before SQL initialization finishes. This is a plausible cause, not confirmed. Real readiness and live census remain pending.


**2026-12-11 OPT07A R2 PASS:** verified evidence archive, 107 tables, 43,069,215 physical rows, 70 views, 23 inline table-valued functions, 124 foreign keys; 52 OPT06B receipts and 182 MIMIT partitions reported PASS. OPT07B read-only core semantic/cross-source regression candidate implemented; runtime pending. See [current gate](OPT07B_SEMANTICS.md). Final delivery and Full certification remain open.


**2026-12-11 OPT07B runtime PASS:** 42 dataset routes, exact live inventories, 564 national / 11,796 regional monthly groups, 287,541,095 comparable MIMIT observations, 336 unique smoke-panel rows over 84 months. Independent ZIP SHA/CRC and eight additive-statistic CSV reconciliation PASS. Core semantic gate accepted within documented limits; OPT08A backup candidate implemented, runtime pending. See [backup gate](OPT08A_BACKUP.md). Final release and independent restore remain open; Full not certified.
