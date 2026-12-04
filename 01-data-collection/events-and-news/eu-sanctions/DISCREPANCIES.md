# Discrepancy Register — eu-sanctions

**Audit status: NOT YET COMPLETED** (S03 and S05 findings logged, 2026-12-04). No claim of zero discrepancies is made merely because this file is empty.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| EUS-001 | 31 corrigenda (CELEX `...R(nn)`) of the seven base acts, listed in the relation CSVs | Acquisition | HTTP 404 for `Accept-Language: eng` in both snapshots | None. Likely corrigenda that concern other language versions only (unproven; a corrigendum of Category 2 existed only in Czech) | Manifests `raw/SNAPSHOT_MANIFEST_20261203T221412Z.csv`, `raw/SNAPSHOT_MANIFEST_20261203T222226Z.csv` | Open: S04 checks per corrigendum which languages exist; no correction |
| EUS-002 | `https://eur-lex.europa.eu/content/legal-notice/legal-notice.html`, 2026-12-03 | Reuse-terms evidence | Stored response (2,038 bytes) is an AWS WAF bot-challenge page, recorded as `ok` in `SNAPSHOT_MANIFEST_20261203T221412Z.csv` | Notice text from the Category 2 snapshot of 2026-12-01 (SHA-256 `de23f6cd...c4ba54`); the challenge was not bypassed; the script now records such pages as blocked | `raw/20261203T221412Z/eurlex_legal_notice.html` | Open: re-snapshot the notice when reachable; raw file kept as received |
| EUS-003 | 32022D1313, Council Decision (CFSP) 2022/1313 | Adoption date | Cellar `work_date_document` 2022-07-26 | Text: "Done at Brussels, 25 July 2022" and title "of 25 July 2022"; OJ L 198/17 of 2022-07-27 | `raw/20261203T221412Z/eu_32022D1313.xhtml`; `raw/20261203T221412Z/sparql_relations_32014D0512.csv` | Verified: the authentic text is the date source; provider metadata not used for dates (no correction needed) |
| EUS-004 | 32013R0517 (Croatia accession adaptation) | Entry into force | "subject to and as from the date of the entry into force of the Treaty of Accession of Croatia" | None: the date is not in this text; `effective_date` stays NULL | `raw/20261203T221412Z/eu_32013R0517.xhtml` | Open: no date inferred |
| EUS-005 | 17 candidate acts in `processed/s06_review_acts.csv` | Provision extraction | Energy term only outside articles/annexes (16: recitals, e.g. "International Atomic Energy Agency", or amendments by reference such as Iran crude-oil contract derogations extended by replacing a date: 32015R0229, 32015R1328, 32016R0031, 32015D1337, 32016D0036) or no ELI markup (1: 32014D0776) | None: no provision row is invented; the act-level event is kept | `processed/s06_review_acts.csv` (context quoted per act) | Open: manual review of the amended provision per act before S08 |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.
