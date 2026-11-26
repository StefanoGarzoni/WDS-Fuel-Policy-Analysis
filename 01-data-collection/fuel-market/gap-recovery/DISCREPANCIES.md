# Gap Recovery — discrepancy and outstanding work register

This register supplements the original dataset-specific discrepancy files. See [handoff audit](RECOVERY_HANDOFF_REVIEW_20261125.md) for exact URLs, pages and evidence.

| ID | Evidence / discrepancy | Resolution or next action | State |
| --- | --- | --- | --- |
| GAP-01 | 22/24 missing MIMIT vintages recovered via archive replay; Jan and Jun 2024 missing | Preserve archive provenance; validate actual printed labels and overlaps; do not infer missing observations from missing PDFs | Partial recovery |
| GAP-02 | Two FIGISC plugin endpoints had returned 500 | Both original attachments recovered through direct paths; extract actual rows, not title claims | Recovered |
| GAP-03 | Annual 2025 edition front cover says 1998–2025, tables include 1997 | Use table years; preserve discrepancy in audit | Resolved for candidate extraction |
| GAP-04 | EUR/klt versus EUR/L | Exact divide by 1,000; retain original text/unit and conversion | Validated in candidate extraction; SQL pending |
| GAP-05 | Petrol Jan 2002 residual 0.14 EUR/klt | Preserve all printed numbers; flag arithmetic anomaly, no silent correction | Documented |
| GAP-06 | FIGISC network service and biofuel-cost definitions | Distinct network, service and basis; do not treat as net profit | Extraction/model pending |
| GAP-07 | IEA 1990–2000 guessed archive URLs return 404; 2001–2011 acquired | Do not infer nonexistence; review actual issue dates, FOB basis and product grades | Partial recovery |
| GAP-08 | OPEC Apr 2004, Apr 2005 and Jan 2008 missing report candidates | Check overlap from adjacent reports, preserve original month and grade | Open |
| GAP-09 | Pre-1996 directly equivalent annual and pre-2000 monthly Italian series not established | Keep open; no invented data or conflation of other benchmarks | Open |
| GAP-10 | Release create HTTP 504/500 and graphical upload failed | Exact original ZIP retained via seven Git blobs in pinned dedicated archive branch; fresh clone and independent manifest/blob verification passed | Resolved (archive retention PASS) |
| GAP-11 | 3,016 FIGISC candidates and remaining recovered reports not covered by old SQL proof | Complete extraction, reconcile duplicates/semantics, extend schema and execute real SQL tests; additive certificates only | Integration pending |

## Alternative original archive retention (2026-11-25)

**Retention PASS (2026-11-25).** [Pinned original archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) at `9cdd2804edeac8c4aa2e7a49238c847a6254ae41`, branch `archive/cif-med-gap-recovery-20261125`. All seven binary parts (228,289,667 bytes total) are present. Original SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Owner's actual fresh remote clone verified every part and full concatenated archive; independently recomputed SHA-256 of all seven slices of the supplied original ZIP matched the remote manifest and all seven Git blob IDs matched the live remote tree. [Machine-readable retention evidence](recovery_20261125/archive_retention_evidence.json). The original Release attempt failed and was superseded; no Release asset is claimed. No merge of archival branch, no force push, no LFS.

## Recovered corpus extraction — 2026-11-26

[Extraction completion and discrepancies](EXTRACTION_COMPLETION_20261126.md): 10,147 candidate original printed cells (5,495 quotes + 4,652 margins), including 3,016 prior national FIGISC cells and 7,131 newly extracted MIMIT/network/IEA/OPEC cells. 127 contributing PDFs, 153 source-ID/PDF snapshots; double replay identical; 0 layout errors. 182 nonapplicable/unverified records and 36 conflicting groups retained in QA. No new S09 yet. Real SQL integration and final source routing remain pending.
