# Discrepancies — refined wholesale

**Current status: S09 for base and recovered scopes.** [Certificate](CERTIFICATION.md) · [Full recovery register](../gap-recovery/DISCREPANCIES.md).

| ID | Evidence / discrepancy | Decision / state |
| --- | --- | --- |
| CIF-SRC-01 | MIMIT index vintages differ; 24 monthly reports initially 404 | 22 recovered via Wayback, Jan/Jun 2024 publications remain missing. Existing combined MIMIT month coverage is not a missing-month claim. |
| CIF-SRC-02 | Two FIGISC plugin URLs returned 500; title does not prove table coverage | Both direct attachments recovered and actual periods verified; annual 1996–2025, monthly Jan 2000–May 2024. |
| CIF-RIGHTS-01 | Public access does not establish commercial redistribution rights | Owner reported university authorization for private academic use on 2026-11-24; preserve attribution, no public redistribution license asserted. |
| CIF-EXTRACT-01 | Base charts contain unlabeled/ambiguous points | 436 quarterly quote slots excluded; 44 recovered charts parsed using printed labels and verified dates, no geometric value inference. |
| CIF-UNIT-01 | Base FIGISC diesel $/LT header conflicts with EUR/L | 25 exact matching published values corroborate EUR/L; retain literal original label. Recovery EUR/klt conversion exact; no mass/volume or FX guesses. |
| CIF-CONFLICT-01 | Different publication vintages report different values | Base two cross-family one-cent quote differences and recovery semantic conflicts retained; no first-wins. |
| CIF-BASIS-01 | IEA FOB, OPEC differing grades, FIGISC regional USD/bbl | Separate series, units, grades and basis; not a single CIF MED 10 ppm series. |

[Base QA](processed/extraction_qa.json) · [Base handoff audit](SOURCE_HANDOFF_AUDIT_20261124.md) · [Recovery completion](../gap-recovery/EXTRACTION_COMPLETION_20261126.md). [Previous detailed documentation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/06ed63609abdd705f6b49390b2ffd18dbede77ae/01-data-collection/fuel-market/refined-wholesale/DISCREPANCIES.md) (historical states; not current status).
