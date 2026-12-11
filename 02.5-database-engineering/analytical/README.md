# Analytical Database profile (default)

**Populated SQL candidate; final certification pending (2026-12-10).** SQL Server research database optimized for aggregate analysis. All non-MIMIT certified data retain their certified information; HICP uses a lossless packed series representation with filtered expansion. MIMIT historical price/registry originals remain in Phase 1 immutable archives; the analytical database persists derived summaries rather than the 480.5 million historical facts. Retain the certified current daily feed and its separate source identity.

Three summary tables: province-day without brand, province-ISO-week with brand, province-calendar-month without brand; shared lineage, QA, unknown coverage and profile capabilities. Preserve actual source grain in Full and avoid silent semantic substitution in historical-grain views. HICP retains all native observations; see [optimization review](../OPTIMIZATION_REVIEW_20261209.md).

The MIMIT aggregation/global load, packed HICP and C4/C5 integration runners are implemented and owner-executed. Final standalone build/restore entry point is planned. [ER](ER.md) · [methodology](AGGREGATION_METHODOLOGY.md) · [analysis scope](ANALYSIS_SCOPE.md) · [resource plan](../RESOURCE_PLAN.md) · [setup](../SETUP_DATABASE.md).

Estimated local wall time 12–24 h on fixed PC or 8–18 h with both machines, conditional on measured normalization, C4/C5, transfer, validation and restore. Prefer existing PCs, independent jobs via private release packages and measured capacity; rental only if benchmark shows clear need.

Fixed PC only. [HICP packing pilot](pack_hicp.py) and [083 SQL candidate](schema/083_hicp_packed_candidate.sql) passed scoped owner execution.

[OPT05 global MIMIT runner](aggregate_mimit_global.py): fixed-PC-only resumable 47-quarter processing, exact weekly boundary recomputation, mapping inventories; 47/47 quarters and 19,592,220 groups loaded under independent analytical identity. OPT06B R3 C4/C5 passed scoped integration; independent ZIP review complete. Final global certification pending.

[OPT07 acceptance](OPT07_ACCEPTANCE.md) · [OPT06B R3 review](evidence/opt06b_r3_review_20261210.json). Actual table census and physical ER verification are pending OPT07A; semantic mapping is pending OPT07B.


**2026-12-11 OPT07A R2 PASS:** verified evidence archive, 107 tables, 43,069,215 physical rows, 70 views, 23 inline table-valued functions, 124 foreign keys; 52 OPT06B receipts and 182 MIMIT partitions reported PASS. OPT07B read-only core semantic/cross-source regression candidate implemented; runtime pending. See [current gate](OPT07B_SEMANTICS.md). Final delivery and Full certification remain open.


**2026-12-11 OPT07B runtime PASS:** 42 dataset routes, exact live inventories, 564 national / 11,796 regional monthly groups, 287,541,095 comparable MIMIT observations, 336 unique smoke-panel rows over 84 months. Independent ZIP SHA/CRC and eight additive-statistic CSV reconciliation PASS. Core semantic gate accepted within documented limits; OPT08A backup candidate implemented, runtime pending. See [backup gate](OPT08A_BACKUP.md). Final release and independent restore remain open; Full not certified.


**2026-12-11 OPT08A R2 PASS:** verified evidence and manifest; 5,335,990,272-byte backup, ten chunks, 138.315 seconds, 107 tables / 43,069,215 rows. Root setup and private prerelease upload/independent restore candidates implemented, runtime pending. See [delivery gate](OPT08B_DELIVERY.md). Full/rebuild remain uncertified; final release not yet promoted.
