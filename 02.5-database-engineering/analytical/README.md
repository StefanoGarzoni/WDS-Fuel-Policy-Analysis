# Analytical Database profile (default)

**Design only.** SQL Server research database optimized for aggregate analysis. All non-MIMIT certified data retain their certified information; HICP uses a lossless packed series representation with filtered expansion. MIMIT historical price/registry originals remain in Phase 1 immutable archives; the analytical database persists derived summaries rather than the 480.5 million historical facts. Retain the certified current daily feed and its separate source identity.

Three summary tables: province-day without brand, province-ISO-week with brand, province-calendar-month without brand; shared lineage, QA, unknown coverage and profile capabilities. Preserve actual source grain in Full and avoid silent semantic substitution in historical-grain views. HICP retains all native observations; see [optimization review](../OPTIMIZATION_REVIEW_20261209.md).

Planned Python `build_database.py` and `aggregate_mimit.py`, schema migrations, tests, manifests, evidence and shared utilities. No working code is claimed yet. [ER](ER.md) · [methodology](AGGREGATION_METHODOLOGY.md) · [analysis scope](ANALYSIS_SCOPE.md) · [resource plan](../RESOURCE_PLAN.md) · [setup](../SETUP_DATABASE.md).

Estimated local wall time 12–24 h on fixed PC or 8–18 h with both machines, conditional on measured normalization, C4/C5, transfer, validation and restore. Prefer existing PCs, independent jobs via private release packages and measured capacity; rental only if benchmark shows clear need.

Fixed PC only. [HICP packing pilot](pack_hicp.py) and [083 SQL candidate](schema/083_hicp_packed_candidate.sql) are implemented but not yet runtime-certified. No SQL changes applied.

[OPT05 global MIMIT runner](aggregate_mimit_global.py): fixed-PC-only resumable 47-quarter processing, exact weekly boundary recomputation, mapping inventories; owner run pending. OPT04 owner terminal reports both MIMIT and HICP pilot PASS; independent ZIP verification pending. No final SQL integration yet.
