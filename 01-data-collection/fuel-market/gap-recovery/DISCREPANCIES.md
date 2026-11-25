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
| GAP-10 | Recovery Release create returned HTTP 504; no release found afterwards | Create metadata separately, upload exact archive, verify digest and size | Retention pending |
| GAP-11 | 3,016 FIGISC candidates and remaining recovered reports not covered by old SQL proof | Complete extraction, reconcile duplicates/semantics, extend schema and execute real SQL tests; additive certificates only | Integration pending |

## Alternative original archive retention (2026-11-25)

The owner retried Release creation without assets (HTTP 500), pushed the exact tag successfully, and retried creation with `--verify-tag` (HTTP 500). The graphical file upload also failed. Live API verification confirms the original tag points to the intended checkpoint, but neither the Release nor the archive branch exists yet. The alternative is [archive_recovery_git.py](archive_recovery_git.py): split the unchanged ZIP into seven binary pieces (32 MiB maximum), with per-piece and full SHA-256 manifest, and retain it in the separate `archive/cif-med-gap-recovery-20261125` Git branch. No Git LFS, no force push, no change to main data, no hosted Actions. The script verifies a fresh remote checkout, not just the upload response; local synthetic Git roundtrip, idempotent retry and corruption rejection passed. Real upload and server roundtrip are still pending. Ordinary full repository clones may download the archival branch; future clones can use `--single-branch --branch main`. The original tag remains untouched; do not claim the failed Release exists. The archive branch and its pinned commit will be documented after actual verification.
