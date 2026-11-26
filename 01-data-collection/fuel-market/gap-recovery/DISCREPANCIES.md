# Gap Recovery — discrepancy and outstanding work register

This register supplements the original dataset-specific discrepancy files. See [handoff audit](RECOVERY_HANDOFF_REVIEW_20261125.md) for exact URLs, pages and evidence.

| ID | Evidence / discrepancy | Resolution or next action | State |
| --- | --- | --- | --- |
| GAP-01 | 22/24 missing MIMIT vintages recovered via archive replay; Jan and Jun 2024 missing | Preserve archive provenance; printed labels and overlaps validated; do not infer missing observations from missing PDFs | Partial recovery |
| GAP-02 | Two FIGISC plugin endpoints had returned 500 | Both original attachments recovered through direct paths; extract actual rows, not title claims | Recovered |
| GAP-03 | Annual 2025 edition front cover says 1998–2025, tables include 1997 | Use table years; preserve discrepancy in audit | Resolved; S09 |
| GAP-04 | EUR/klt versus EUR/L | Exact divide by 1,000; retain original text/unit and conversion | Validated; SQL passed |
| GAP-05 | Petrol Jan 2002 residual 0.14 EUR/klt | Preserve all printed numbers; flag arithmetic anomaly, no silent correction | Documented |
| GAP-06 | FIGISC network service and biofuel-cost definitions | Distinct network, service and basis; do not treat as net profit | Extracted; schema and SQL passed |
| GAP-07 | IEA 1990–2000 guessed archive URLs return 404; 2001–2011 acquired | Do not infer nonexistence; acquired issue dates, FOB basis and grades checked | Partial recovery |
| GAP-08 | OPEC Apr 2004, Apr 2005 and Jan 2008 missing report candidates | Original month and grade preserved; missing report candidates remain documented | Open |
| GAP-09 | Pre-1996 directly equivalent annual and pre-2000 monthly Italian series not established | Keep open; no invented data or conflation of other benchmarks | Open |
| GAP-10 | Release create HTTP 504/500 and graphical upload failed | Exact original ZIP retained via seven Git blobs in pinned dedicated archive branch; fresh clone and independent manifest/blob verification passed | Resolved (archive retention PASS) |
| GAP-11 | 10,147 recovered observations required additive SQL proof | Real combined SQL import, full-field, lineage, view and rollback checks passed; source-specific exports routed and certified | Resolved (S09) |


**GAP-12 (SQL collation): resolved.** Error 468 on 028 fixed by matching binary unit collations; owner real SQL passed at tested commit `9a839e0`. [SQL evidence](recovery_20261125/sql_integration_evidence.json).

**Current scope:** 16 unsuccessful acquisition candidates, 182 exclusions, 36 conflicting semantic groups remain explicitly documented. See [completion audit](EXTRACTION_COMPLETION_20261126.md) and [final review](README.md#final-additive-s09-review--2026-11-26). [Previous detailed documentation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/06ed63609abdd705f6b49390b2ffd18dbede77ae/01-data-collection/fuel-market/gap-recovery/DISCREPANCIES.md) (historical states; not current status).
